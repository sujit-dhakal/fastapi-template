import pytest
from pydantic import ValidationError

from app.core.config import Settings, get_settings

VALID_URL = "postgresql+asyncpg://user:s3cret@localhost:5432/app"


def make_settings(**overrides: object) -> Settings:
    values: dict[str, object] = {"database_url": VALID_URL, **overrides}
    return Settings(_env_file=None, **values)  # type: ignore[arg-type]


def test_defaults() -> None:
    settings = make_settings()

    assert settings.environment == "development"
    assert settings.log_level == "INFO"
    assert settings.db_echo is False


def test_reads_values_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", VALID_URL)
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("LOG_LEVEL", "WARNING")
    monkeypatch.setenv("DB_POOL_SIZE", "20")

    settings = Settings(_env_file=None)

    assert settings.database_url.get_secret_value() == VALID_URL
    assert settings.environment == "production"
    assert settings.log_level == "WARNING"
    assert settings.db_pool_size == 20


def test_database_url_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(ValidationError, match="database_url"):
        Settings(_env_file=None)


@pytest.mark.parametrize(
    "url",
    [
        "postgresql://user:pw@localhost/app",
        "postgresql+psycopg://user:pw@localhost/app",
        "sqlite+aiosqlite:///app.db",
        "not a url",
    ],
)
def test_database_url_must_use_asyncpg_driver(url: str) -> None:
    with pytest.raises(ValidationError, match="postgresql\\+asyncpg"):
        make_settings(database_url=url)


def test_database_url_is_not_leaked_in_repr() -> None:
    settings = make_settings()

    assert "s3cret" not in repr(settings)
    assert "s3cret" not in str(settings.model_dump())


def test_invalid_environment_is_rejected() -> None:
    with pytest.raises(ValidationError, match="environment"):
        make_settings(environment="staging")


@pytest.mark.parametrize("field", ["db_pool_size", "db_max_overflow"])
def test_pool_sizes_reject_negative_values(field: str) -> None:
    with pytest.raises(ValidationError, match=field):
        make_settings(**{field: -1})


def test_invalid_log_level_is_rejected() -> None:
    with pytest.raises(ValidationError, match="log_level"):
        make_settings(log_level="LOUD")


def test_get_settings_is_cached(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", VALID_URL)
    get_settings.cache_clear()
    try:
        assert get_settings() is get_settings()
    finally:
        get_settings.cache_clear()
