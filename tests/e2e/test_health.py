from httpx import AsyncClient


async def test_service_is_live_and_ready_with_a_real_database(e2e_client: AsyncClient) -> None:
    live = await e2e_client.get("/api/v1/health/live")
    ready = await e2e_client.get("/api/v1/health/ready")

    assert live.status_code == 200
    assert ready.status_code == 200
    assert ready.json() == {"status": "ok"}


async def test_unknown_route_returns_the_error_envelope(e2e_client: AsyncClient) -> None:
    response = await e2e_client.get("/api/v1/nope")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
