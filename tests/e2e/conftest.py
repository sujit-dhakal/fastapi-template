"""Full stack: real app, real lifespan, real (test) PostgreSQL with migrations applied."""

from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import Settings
from app.infrastructure.database.models import Base
from app.main import create_app


@pytest.fixture
async def e2e_client(test_settings: Settings, migrated_database: str) -> AsyncIterator[AsyncClient]:
    app = create_app(test_settings)
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield client


@pytest.fixture(autouse=True)
async def clean_tables(migrated_database: str) -> AsyncIterator[None]:
    """E2E tests commit for real, so empty every application table afterwards."""
    yield
    tables = ", ".join(f'"{table.name}"' for table in Base.metadata.sorted_tables)
    if not tables:
        return
    engine = create_async_engine(migrated_database, poolclass=NullPool)
    try:
        async with engine.begin() as connection:
            await connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    finally:
        await engine.dispose()
