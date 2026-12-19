"""Composition root: the only place concrete infrastructure meets abstractions.

Routers depend on the providers below (and, as features are added, on use-case
providers built from ``get_unit_of_work``). Tests replace any of them with
``app.dependency_overrides``.
"""

from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import Depends, Request

from app.application.unit_of_work import UnitOfWork
from app.infrastructure.database.engine import Database
from app.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork

ReadinessProbe = Callable[[], Awaitable[bool]]


def get_database(request: Request) -> Database:
    """The process-wide Database created in the application lifespan."""
    database: Database = request.app.state.db
    return database


def get_unit_of_work(database: Annotated[Database, Depends(get_database)]) -> UnitOfWork:
    return SqlAlchemyUnitOfWork(database.session_factory)


def get_readiness_probe(database: Annotated[Database, Depends(get_database)]) -> ReadinessProbe:
    return database.ping
