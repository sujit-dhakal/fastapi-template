import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from app.presentation.api.dependencies import ReadinessProbe, get_readiness_probe


def probe_returning(result: bool) -> ReadinessProbe:
    async def probe() -> bool:
        return result

    return probe


async def test_liveness_does_not_need_the_database(client: AsyncClient) -> None:
    response = await client.get("/api/v1/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize(
    ("database_up", "status", "body"),
    [(True, 200, {"status": "ok"}), (False, 503, {"status": "unavailable"})],
)
async def test_readiness_reflects_the_database(
    app: FastAPI, client: AsyncClient, database_up: bool, status: int, body: dict[str, str]
) -> None:
    app.dependency_overrides[get_readiness_probe] = lambda: probe_returning(database_up)

    response = await client.get("/api/v1/health/ready")

    assert response.status_code == status
    assert response.json() == body


async def test_openapi_documents_versioned_endpoints(client: AsyncClient) -> None:
    response = await client.get("/openapi.json")

    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/api/v1/health/live" in paths
    assert "/api/v1/health/ready" in paths
    assert "503" in paths["/api/v1/health/ready"]["get"]["responses"]


async def test_interactive_docs_are_served(client: AsyncClient) -> None:
    response = await client.get("/docs")

    assert response.status_code == 200
