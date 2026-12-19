from fastapi import FastAPI
from starlette.requests import Request

from app.infrastructure.database.engine import Database
from app.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork
from app.presentation.api.dependencies import (
    get_database,
    get_readiness_probe,
    get_unit_of_work,
)
from tests.integration.api.conftest import UNUSED_DATABASE_URL


def request_for(app: FastAPI) -> Request:
    return Request({"type": "http", "app": app})


async def test_database_comes_from_application_state(app: FastAPI) -> None:
    database = Database(UNUSED_DATABASE_URL)
    app.state.db = database
    try:
        assert get_database(request_for(app)) is database
    finally:
        await database.dispose()


async def test_unit_of_work_uses_the_application_session_factory() -> None:
    database = Database(UNUSED_DATABASE_URL)
    try:
        uow = get_unit_of_work(database)

        assert isinstance(uow, SqlAlchemyUnitOfWork)
        assert uow._session_factory is database.session_factory
    finally:
        await database.dispose()


async def test_readiness_probe_pings_the_database() -> None:
    database = Database(UNUSED_DATABASE_URL)
    try:
        probe = get_readiness_probe(database)

        assert await probe() is False  # nothing listens on port 1
    finally:
        await database.dispose()
