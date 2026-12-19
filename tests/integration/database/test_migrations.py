from typing import Any

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Connection
from sqlalchemy.ext.asyncio import AsyncEngine

from app.infrastructure.database.models import Base


async def test_migrations_match_the_orm_models(db_engine: AsyncEngine) -> None:
    """Fails when a model changes without a matching Alembic revision."""

    def diff(connection: Connection) -> list[Any]:
        return list(compare_metadata(MigrationContext.configure(connection), Base.metadata))

    async with db_engine.connect() as connection:
        differences = await connection.run_sync(diff)

    assert differences == []
