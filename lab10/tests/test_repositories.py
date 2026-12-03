"""Unit tests for persistence layer repositories."""

from sqlalchemy.orm import Session

from sport_results.repositories import AthleteRepository, ResultRepository, SportRepository


def test_sport_repository_crud(test_session: Session) -> None:
    repo = SportRepository(test_session)
    created = repo.create("Плавання 100м", "сек", is_lower_better=True)
    assert created.id > 0
    assert repo.get_by_name("Плавання 100м") is not None

    updated = repo.update(created, unit="секунди")
    assert updated.unit == "секунди"
    assert len(repo.list_all()) == 1

    repo.delete(updated)
    assert repo.get_by_id(created.id) is None


def test_athlete_and_result_repositories(test_session: Session) -> None:
    sport_repo = SportRepository(test_session)
    athlete_repo = AthleteRepository(test_session)
    result_repo = ResultRepository(test_session)

    sport = sport_repo.create("Метання списа", "м", is_lower_better=False)
    athlete = athlete_repo.create("Ольга Харлан", "Україна", 33)

    matched = athlete_repo.list_all(name_query="Харлан", country="Укр")
    assert len(matched) == 1

    res = result_repo.create(athlete.id, sport.id, 64.5, "Дорослі", "Чемпіонат")
    assert res.id > 0

    filtered = result_repo.filter_by_sport(sport.id, category="Дорослі", min_score=60.0)
    assert len(filtered) == 1
    assert filtered[0].score == 64.5

    result_repo.update(res, score=66.1)
    assert len(result_repo.list_all()) == 1
    result_repo.delete(res)
    assert len(result_repo.list_all()) == 0
