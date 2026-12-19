from sqlalchemy import text

from app.infrastructure.database.engine import Database

UNREACHABLE_URL = "postgresql+asyncpg://nobody:nothing@127.0.0.1:1/unreachable_test"


async def test_ping_succeeds_against_a_running_database(migrated_database: str) -> None:
    database = Database(migrated_database)
    try:
        assert await database.ping() is True
    finally:
        await database.dispose()


async def test_ping_fails_without_raising_when_database_is_unreachable() -> None:
    database = Database(UNREACHABLE_URL)
    try:
        assert await database.ping() is False
    finally:
        await database.dispose()


async def test_session_factory_creates_working_sessions(migrated_database: str) -> None:
    database = Database(migrated_database, pool_size=1, max_overflow=0)
    try:
        async with database.session_factory() as session:
            result = await session.execute(text("SELECT 41 + 1"))
            assert result.scalar_one() == 42
            assert session.sync_session.expire_on_commit is False
    finally:
        await database.dispose()
