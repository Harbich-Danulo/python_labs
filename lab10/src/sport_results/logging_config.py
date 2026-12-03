"""Production logging configuration driven by LOG_LEVEL environment variable."""

import logging

from sport_results.config import get_settings


def configure_logging(level_override: str | None = None) -> logging.Logger:
    """Configure root logging level and format from application settings.

    Args:
        level_override: Optional explicit logging level name.

    Returns:
        Configured package logger instance.
    """
    settings = get_settings()
    level_name = (level_override or settings.log_level).strip().upper()
    numeric_level = getattr(logging, level_name, logging.INFO)

    logging.basicConfig(
        level=numeric_level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        force=True,
    )
    package_logger = logging.getLogger("sport_results")
    package_logger.setLevel(numeric_level)
    return package_logger
