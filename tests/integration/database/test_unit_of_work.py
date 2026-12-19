import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession, async_sessionmaker

from app.application.unit_of_work import UnitOfWork
from app.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork

INSERT = text("INSERT INTO uow_probe (value) VALUES ('x')")


@pytest.fixture
async def probe_table(db_connection: AsyncConnection) -> None:
    """A throwaway table; the DDL is rolled back with the test's outer transaction."""
    await db_connection.execute(text("CREATE TABLE uow_probe (value text NOT NULL)"))


async def count_rows(connection: AsyncConnection) -> int:
    result = await connection.execute(text("SELECT count(*) FROM uow_probe"))
    return int(result.scalar_one())


@pytest.fixture
def uow(session_factory: async_sessionmaker[AsyncSession]) -> SqlAlchemyUnitOfWork:
    return SqlAlchemyUnitOfWork(session_factory)


@pytest.mark.usefixtures("probe_table")
async def test_commit_persists_changes(
    uow: SqlAlchemyUnitOfWork, db_connection: AsyncConnection
) -> None:
    async with uow:
        await uow.session.execute(INSERT)
        await uow.commit()

    assert await count_rows(db_connection) == 1


@pytest.mark.usefixtures("probe_table")
async def test_leaving_without_commit_rolls_back(
    uow: SqlAlchemyUnitOfWork, db_connection: AsyncConnection
) -> None:
    async with uow:
        await uow.session.execute(INSERT)

    assert await count_rows(db_connection) == 0


@pytest.mark.usefixtures("probe_table")
async def test_exception_rolls_back_and_propagates(
    uow: SqlAlchemyUnitOfWork, db_connection: AsyncConnection
) -> None:
    async def insert_then_fail() -> None:
        async with uow:
            await uow.session.execute(INSERT)
            raise RuntimeError("boom")

    with pytest.raises(RuntimeError, match="boom"):
        await insert_then_fail()

    assert await count_rows(db_connection) == 0


@pytest.mark.usefixtures("probe_table")
async def test_explicit_rollback_discards_changes(
    uow: SqlAlchemyUnitOfWork, db_connection: AsyncConnection
) -> None:
    async with uow:
        await uow.session.execute(INSERT)
        await uow.rollback()
        await uow.commit()

    assert await count_rows(db_connection) == 0


@pytest.mark.usefixtures("probe_table")
async def test_can_be_reused_for_a_new_transaction(
    uow: SqlAlchemyUnitOfWork, db_connection: AsyncConnection
) -> None:
    async with uow:
        await uow.session.execute(INSERT)
        await uow.commit()
    async with uow:
        await uow.session.execute(INSERT)
        await uow.commit()

    assert await count_rows(db_connection) == 2


def test_session_is_unavailable_outside_the_context(uow: SqlAlchemyUnitOfWork) -> None:
    with pytest.raises(RuntimeError, match="async with"):
        _ = uow.session


async def test_nested_use_is_rejected(uow: SqlAlchemyUnitOfWork) -> None:
    async with uow:
        with pytest.raises(RuntimeError, match="already active"):
            await uow.__aenter__()


def test_satisfies_the_application_protocol(uow: SqlAlchemyUnitOfWork) -> None:
    port: UnitOfWork = uow  # checked by mypy
    assert port is uow
