"""Pytest fixtures for isolated SQLite testing, TestClient, and AsyncClient."""

from collections.abc import AsyncGenerator, Generator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient
from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from sport_results.analytics import analytics_cache
from sport_results.api import app
from sport_results.database import get_session
from sport_results.models import Base
from sport_results.services import SportsService


@pytest.fixture(autouse=True)
def reset_analytics_cache() -> Generator[None, None, None]:
    """Ensure clean analytics LRU cache state for every test."""
    analytics_cache.invalidate_all()
    yield
    analytics_cache.invalidate_all()


@pytest.fixture(scope="function")
def test_engine() -> Generator[Engine, None, None]:
    """Create isolated in-memory SQLite engine with foreign keys enabled."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False,
    )

    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection: Any, _connection_record: Any) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture(scope="function")
def test_session(test_engine: Engine) -> Generator[Session, None, None]:
    """Create an isolated SQLAlchemy session."""
    session_factory = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="function")
def client(test_engine: Engine) -> Generator[TestClient, None, None]:
    """Create synchronous FastAPI TestClient with overridden database dependency."""
    session_factory = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)

    def _override_get_session() -> Generator[Session, None, None]:
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_session] = _override_get_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
async def async_client(test_engine: Engine) -> AsyncGenerator[AsyncClient, None]:
    """Create asynchronous HTTPX client bound via ASGITransport."""
    session_factory = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)

    def _override_get_session() -> Generator[Session, None, None]:
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_session] = _override_get_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def seed_data(test_session: Session) -> dict[str, Any]:
    """Populate initial sports, athletes, and results for tests."""
    service = SportsService(test_session)
    s1 = service.register_sport("Біг на 100м", "сек", is_lower_better=True)
    s2 = service.register_sport("Стрибки у довжину", "м", is_lower_better=False)

    a1 = service.register_athlete("Данило Гарбіч", "Україна", 21)
    a2 = service.register_athlete("Олександр Зінченко", "Україна", 27)

    r1 = service.record_result(a1.id, s1.id, 10.35, "Фінал", "Меморіал")
    r2 = service.record_result(a2.id, s1.id, 11.20, "Дорослі", "Кубок")
    r3 = service.record_result(a1.id, s2.id, 7.85, "Дорослі", "Універсіада")

    return {
        "sports": [s1, s2],
        "athletes": [a1, a2],
        "results": [r1, r2, r3],
    }
