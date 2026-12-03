"""CLI entrypoint and application bootstrapper for sport-results."""

import argparse
import logging
from typing import Sequence

import uvicorn
from sqlalchemy.orm import Session

from sport_results import __version__
from sport_results.config import get_settings
from sport_results.database import SessionLocal, init_db
from sport_results.logging_config import configure_logging
from sport_results.services import SportsService

logger = logging.getLogger(__name__)


def seed_initial_data() -> None:
    """Populate initial sports, athletes, and results when the database is empty."""
    init_db()
    session: Session = SessionLocal()
    try:
        service = SportsService(session)
        if not service.list_sports():
            logger.info("Seeding initial domain data for Sports Results system...")
            s1 = service.register_sport("Біг на 100м", "сек", is_lower_better=True)
            s2 = service.register_sport("Плавання 50м", "сек", is_lower_better=True)
            s3 = service.register_sport("Стрибки у довжину", "м", is_lower_better=False)

            a1 = service.register_athlete("Данило Гарбіч", "Україна", 21)
            a2 = service.register_athlete("Олександр Зінченко", "Україна", 27)
            a3 = service.register_athlete("Ярослава Магучіх", "Україна", 22)
            a4 = service.register_athlete("Михайло Романчук", "Україна", 28)

            service.record_result(a1.id, s1.id, 10.35, "Фінал", "Меморіал")
            service.record_result(a2.id, s1.id, 11.20, "Дорослі", "Кубок НОК")
            service.record_result(a4.id, s2.id, 21.80, "Дорослі", "Олімпійський відбір")
            service.record_result(a1.id, s2.id, 24.15, "Юніори", "Кубок ректора")
            service.record_result(a3.id, s3.id, 8.12, "Дорослі", "Diamond League")
            service.record_result(a1.id, s3.id, 7.85, "Дорослі", "Універсіада")
            logger.info("Initial dataset seeded successfully.")
    finally:
        session.close()


def main(argv: Sequence[str] | None = None) -> None:
    """Run CLI for verifying configuration, seeding database, or starting API server."""
    parser = argparse.ArgumentParser(
        prog="sport-results",
        description="Production CLI for Sports Results Management API (Variant 9).",
    )
    parser.add_argument(
        "--serve",
        action="store_true",
        help="Start Uvicorn production ASGI server",
    )
    parser.add_argument(
        "--seed",
        action="store_true",
        help="Initialize database and seed initial domain dataset",
    )
    args = parser.parse_args(argv)

    settings = get_settings()
    configure_logging(settings.log_level)

    if args.seed:
        seed_initial_data()
        print("Database initialized and seeded.")
        return

    if args.serve:
        seed_initial_data()
        logger.info("Starting Uvicorn on %s:%s", settings.host, settings.port)
        uvicorn.run(
            "sport_results.api:app",
            host=settings.host,
            port=settings.port,
            reload=not settings.is_production,
            log_level=settings.log_level.lower(),
        )
        return

    logger.info(
        "%s v%s | env=%s | log_level=%s | db=%s",
        settings.app_name,
        __version__,
        settings.environment,
        settings.log_level,
        settings.database_url,
    )
    print(
        f"{settings.app_name} v{__version__} "
        f"(env={settings.environment}, log_level={settings.log_level})"
    )


if __name__ == "__main__":
    main()
