"""HTTP contract tests: the real FastAPI app, no database.

The lifespan is not started, so no engine is created; tests override the
dependencies they need.
"""

from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from pydantic import SecretStr

from app.core.config import Settings
from app.main import create_app

UNUSED_DATABASE_URL = "postgresql+asyncpg://unused:unused@127.0.0.1:1/unused_test"


@pytest.fixture
def app() -> FastAPI:
    settings = Settings(
        _env_file=None,
        database_url=SecretStr(UNUSED_DATABASE_URL),
        environment="test",
    )
    return create_app(settings)


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield http_client
