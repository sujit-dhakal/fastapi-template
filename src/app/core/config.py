from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["development", "test", "production"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]

_REQUIRED_SCHEME = "postgresql+asyncpg://"


class Settings(BaseSettings):
    """Application configuration, read from environment variables (and .env locally)."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "FastAPI Template"
    environment: Environment = "development"
    log_level: LogLevel = "INFO"

    database_url: SecretStr
    db_echo: bool = False
    db_pool_size: int = Field(default=5, ge=0)
    db_max_overflow: int = Field(default=10, ge=0)

    @field_validator("database_url")
    @classmethod
    def _require_asyncpg(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value().startswith(_REQUIRED_SCHEME):
            raise ValueError(f"database_url must start with '{_REQUIRED_SCHEME}'")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()  # values come from the environment
