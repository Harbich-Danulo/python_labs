"""Database engine, session lifecycle, and FastAPI dependency management."""

import os
from collections.abc import Generator
from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from sport_results.config import get_settings
from sport_results.models import Base


def build_engine(db_url: str | None = None, echo: bool = False) -> Engine:
    """Create SQLAlchemy Engine configured from settings or explicit URL.

    Enables SQLite foreign key enforcement and thread-safe connection handling.
    """
    target_url = db_url or get_settings().database_url
    connect_args: dict[str, Any] = {}
    if target_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    engine = create_engine(target_url, connect_args=connect_args, echo=echo)
    if target_url.startswith("sqlite"):

        @event.listens_for(engine, "connect")
        def set_sqlite_pragma(dbapi_connection: Any, _connection_record: Any) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


engine: Engine = build_engine()
SessionLocal: sessionmaker[Session] = sessionmaker(
    bind=engine, autoflush=False, expire_on_commit=False
)


def init_db(target_engine: Engine | None = None) -> None:
    """Ensure SQLite parent directory exists and create database tables."""
    resolved_engine = target_engine or engine
    url_str = str(resolved_engine.url)
    if url_str.startswith("sqlite:///") and not url_str.endswith(":memory:"):
        db_file = url_str.removeprefix("sqlite:///")
        parent_dir = os.path.dirname(os.path.abspath(db_file))
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)
    Base.metadata.create_all(bind=resolved_engine)


def get_session() -> Generator[Session, None, None]:
    """Yield a database session and close it after request completion."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
