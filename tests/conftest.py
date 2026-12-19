"""Shared fixtures.

Database fixtures are lazy: unit tests never touch PostgreSQL. Tests that do
need it read ``TEST_DATABASE_URL`` (environment or .env) and nothing else, and
the run is aborted unless that database's name ends in ``_test``.
"""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url

from app.core.config import Settings

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TEST_DATABASE_SUFFIX = "_test"


class SuiteSettings(BaseSettings):
    """Settings that only the test suite reads."""

    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", extra="ignore")

    test_database_url: SecretStr | None = None
    database_url: SecretStr | None = None


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Mark each test by its folder so suites can be run with -m unit/integration/e2e."""
    for item in items:
        parts = item.path.relative_to(PROJECT_ROOT / "tests").parts
        if parts[0] in {"unit", "integration", "e2e"}:
            item.add_marker(getattr(pytest.mark, parts[0]))


def assert_safe_test_database(url: str, app_database_url: str | None) -> None:
    database = make_url(url).database or ""
    if not database.endswith(TEST_DATABASE_SUFFIX):
        pytest.fail(
            f"Refusing to run: test database {database!r} must end in {TEST_DATABASE_SUFFIX!r}.",
            pytrace=False,
        )
    if app_database_url is not None and make_url(app_database_url) == make_url(url):
        pytest.fail("Refusing to run: TEST_DATABASE_URL equals DATABASE_URL.", pytrace=False)


@pytest.fixture(scope="session")
def test_database_url() -> str:
    suite = SuiteSettings()
    if suite.test_database_url is None:
        pytest.fail(
            "TEST_DATABASE_URL is not set. Start the test database with "
            "'docker compose --profile test up -d db-test' and set it in .env, "
            "or run only unit tests with '-m unit'.",
            pytrace=False,
        )
    url = suite.test_database_url.get_secret_value()
    app_url = suite.database_url.get_secret_value() if suite.database_url else None
    assert_safe_test_database(url, app_url)
    return url


@pytest.fixture(scope="session")
def test_settings(test_database_url: str) -> Settings:
    return Settings(
        _env_file=None,
        database_url=SecretStr(test_database_url),
        environment="test",
    )


@pytest.fixture(scope="session")
def migrated_database(test_database_url: str) -> str:
    """Apply all migrations to the test database, proving they also reverse cleanly."""
    config = Config(str(PROJECT_ROOT / "alembic.ini"))
    config.attributes["database_url"] = test_database_url
    config.attributes["configure_logger"] = False

    command.upgrade(config, "head")
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    return test_database_url
