from typing import Any

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from pydantic import BaseModel

from app.application.exceptions import ApplicationError, ConflictError, NotFoundError
from app.domain.exceptions import DomainError


class Payload(BaseModel):
    quantity: int


def raiser(error: Exception) -> Any:
    async def endpoint() -> None:
        raise error

    return endpoint


@pytest.fixture
def app(app: FastAPI) -> FastAPI:
    """The real app plus test-only routes that raise each kind of error."""
    app.add_api_route("/raise/not-found", raiser(NotFoundError("Order 7 not found")))
    app.add_api_route("/raise/conflict", raiser(ConflictError("Email already used")))
    app.add_api_route("/raise/domain", raiser(DomainError("Quantity must be positive")))
    app.add_api_route("/raise/application", raiser(ApplicationError("Cannot do that")))
    app.add_api_route("/raise/unexpected", raiser(RuntimeError("password=hunter2")))

    async def create(payload: Payload) -> Payload:
        return payload

    app.add_api_route("/validate", create, methods=["POST"])
    return app


@pytest.mark.parametrize(
    ("path", "status", "code", "message"),
    [
        ("/raise/not-found", 404, "not_found", "Order 7 not found"),
        ("/raise/conflict", 409, "conflict", "Email already used"),
        ("/raise/domain", 422, "domain_error", "Quantity must be positive"),
        ("/raise/application", 400, "application_error", "Cannot do that"),
    ],
)
async def test_known_errors_map_to_status_and_envelope(
    client: AsyncClient, path: str, status: int, code: str, message: str
) -> None:
    response = await client.get(path)

    assert response.status_code == status
    assert response.json() == {"error": {"code": code, "message": message, "details": None}}


async def test_unexpected_errors_hide_internal_details(client: AsyncClient) -> None:
    response = await client.get("/raise/unexpected")

    assert response.status_code == 500
    assert response.json() == {
        "error": {"code": "internal_error", "message": "Internal server error", "details": None}
    }
    assert "hunter2" not in response.text


async def test_unexpected_errors_are_logged(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    await client.get("/raise/unexpected")

    assert any(
        record.levelname == "ERROR" and record.exc_info is not None for record in caplog.records
    )


async def test_validation_errors_list_fields_without_echoing_input(client: AsyncClient) -> None:
    response = await client.post("/validate", json={"quantity": "secret-value"})

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert error["message"] == "Request validation failed"
    assert error["details"] == [
        {
            "loc": ["body", "quantity"],
            "msg": "Input should be a valid integer, unable to parse string as an integer",
            "type": "int_parsing",
        }
    ]
    assert "secret-value" not in response.text


async def test_malformed_json_is_a_validation_error(client: AsyncClient) -> None:
    response = await client.post(
        "/validate", content=b"{not json", headers={"content-type": "application/json"}
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


async def test_unknown_route_uses_the_envelope(client: AsyncClient) -> None:
    response = await client.get("/does-not-exist")

    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "not_found", "message": "Not Found", "details": None}
    }


async def test_wrong_method_uses_the_envelope(client: AsyncClient) -> None:
    response = await client.delete("/api/v1/health/live")

    assert response.status_code == 405
    assert response.json()["error"]["code"] == "method_not_allowed"
    assert "GET" in response.headers["allow"]
