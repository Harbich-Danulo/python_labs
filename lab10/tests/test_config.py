"""Tests for Pydantic Settings, environment variable overrides, and logging."""

import logging

import pytest

from sport_results.config import Settings, get_settings
from sport_results.logging_config import configure_logging
from sport_results.main import main


def test_default_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ENVIRONMENT", raising=False)
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("LOG_LEVEL", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)

    settings = Settings(_env_file=None)
    assert settings.environment in {"development", "test", "production"}
    assert settings.log_level == "INFO"
    assert settings.database_url == "sqlite:///data/sports.db"
    assert settings.is_production is False


def test_environment_variable_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///tmp/custom.db")
    monkeypatch.setenv("API_KEY", "test-runtime-key")

    settings = Settings(_env_file=None)
    assert settings.environment == "production"
    assert settings.is_production is True
    assert settings.log_level == "DEBUG"
    assert settings.database_url == "sqlite:///tmp/custom.db"
    assert settings.api_key == "test-runtime-key"


def test_logging_configuration_uses_level() -> None:
    logger = configure_logging("DEBUG")
    assert logger.level == logging.DEBUG
    configure_logging("INFO")


def test_cli_default_status(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    get_settings.cache_clear()
    monkeypatch.setenv("ENVIRONMENT", "test")
    monkeypatch.setenv("LOG_LEVEL", "WARNING")
    main([])
    captured = capsys.readouterr()
    assert "Sports Results Management API" in captured.out
    assert "env=test" in captured.out
    assert "log_level=WARNING" in captured.out
    get_settings.cache_clear()
