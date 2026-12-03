"""Production configuration via environment variables and Pydantic Settings."""

from functools import lru_cache
from typing import Optional

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or local .env file."""

    app_name: str = Field(
        default="Sports Results Management API",
        description="Display title for FastAPI and logs",
    )
    environment: str = Field(
        default="development",
        validation_alias=AliasChoices("ENVIRONMENT", "APP_ENV"),
        description="Runtime environment (development, test, production)",
    )
    database_url: str = Field(
        default="sqlite:///data/sports.db",
        description="SQLAlchemy database connection string",
    )
    log_level: str = Field(
        default="INFO",
        description="Python logging level (DEBUG, INFO, WARNING, ERROR)",
    )
    api_key: Optional[str] = Field(
        default=None,
        description="Optional API key supplied strictly via environment",
    )
    secret_key: Optional[str] = Field(
        default=None,
        description="Optional secret key supplied strictly via environment",
    )
    host: str = Field(
        default="0.0.0.0",
        description="Server bind host",
    )
    port: int = Field(
        default=8000,
        ge=1,
        le=65535,
        description="Server bind port",
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def is_production(self) -> bool:
        """Return True when running in production environment."""
        return self.environment.strip().lower() == "production"


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
