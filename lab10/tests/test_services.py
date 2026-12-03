"""Unit tests for SportsService, NumPy analytics, and LRU cache invalidation."""

from typing import Any

import pytest
from sqlalchemy.orm import Session

from sport_results.analytics import analytics_cache, compute_statistics_numpy
from sport_results.services import (
    BusinessValidationError,
    ConflictError,
    EntityNotFoundError,
    SportsService,
)


def test_numpy_statistics_and_empty_case() -> None:
    empty = compute_statistics_numpy([])
    assert empty == {"average": 0.0, "minimum": 0.0, "maximum": 0.0, "std": 0.0}

    stats = compute_statistics_numpy([10.0, 20.0, 30.0])
    assert stats["average"] == 20.0
    assert stats["minimum"] == 10.0
    assert stats["maximum"] == 30.0
    assert stats["std"] > 0.0


def test_service_validation_and_conflicts(test_session: Session) -> None:
    service = SportsService(test_session)
    service.register_sport("Біг 400м", "сек", is_lower_better=True)

    with pytest.raises(ConflictError):
        service.register_sport("Біг 400м", "сек", is_lower_better=True)

    with pytest.raises(BusinessValidationError):
        service.register_athlete("", "Україна", 20)

    with pytest.raises(BusinessValidationError):
        service.register_athlete("Тест", "Україна", 2)

    with pytest.raises(EntityNotFoundError):
        service.get_sport(9999)


def test_cache_hit_and_invalidation_on_mutation(
    test_session: Session, seed_data: dict[str, Any]
) -> None:
    service = SportsService(test_session)
    sprint_id = seed_data["sports"][0].id
    athlete_id = seed_data["athletes"][0].id

    # First call -> cache miss
    stats1 = service.get_sport_statistics(sprint_id)
    assert stats1.total_results == 2
    metrics_after_first = analytics_cache.cache_info()
    assert metrics_after_first["misses"] == 1

    # Second call -> cache hit
    stats2 = service.get_sport_statistics(sprint_id)
    assert stats2 == stats1
    metrics_after_second = analytics_cache.cache_info()
    assert metrics_after_second["hits"] == 1

    # Mutate data -> version increments and cache invalidates cleanly
    service.record_result(athlete_id, sprint_id, 9.98, "Фінал", "Кубок")
    stats3 = service.get_sport_statistics(sprint_id)
    assert stats3.total_results == 3
    assert stats3.min_score == 9.98
