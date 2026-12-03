"""Business logic service coordinating persistence, analytics, and cache invalidation."""

import logging
from typing import Any, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from sport_results.analytics import analytics_cache
from sport_results.models import Athlete, Result, Sport
from sport_results.repositories import AthleteRepository, ResultRepository, SportRepository
from sport_results.schemas import (
    RankedAthleteItem,
    SportRankingResponse,
    SportStatisticsResponse,
)

logger = logging.getLogger(__name__)


class EntityNotFoundError(Exception):
    """Raised when a requested domain entity cannot be found."""


class BusinessValidationError(Exception):
    """Raised when input violates domain validation rules."""


class ConflictError(Exception):
    """Raised when an operation conflicts with existing unique state."""


class SportsService:
    """Application service coordinating domain logic, caching, and persistence."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.sports_repo = SportRepository(session)
        self.athletes_repo = AthleteRepository(session)
        self.results_repo = ResultRepository(session)

    def register_sport(self, name: str, unit: str, is_lower_better: bool = False) -> Sport:
        """Create a new unique sport discipline."""
        clean_name = name.strip()
        if not clean_name:
            raise BusinessValidationError("Назва виду спорту не може бути порожньою.")
        if self.sports_repo.get_by_name(clean_name):
            raise ConflictError(f"Вид спорту '{clean_name}' вже зареєстровано.")
        sport = self.sports_repo.create(clean_name, unit.strip(), is_lower_better)
        logger.info("Registered sport id=%s name='%s'", sport.id, sport.name)
        return sport

    def get_sport(self, sport_id: int) -> Sport:
        """Fetch sport discipline by ID or raise EntityNotFoundError."""
        sport = self.sports_repo.get_by_id(sport_id)
        if not sport:
            raise EntityNotFoundError(f"Вид спорту ID {sport_id} не знайдено.")
        return sport

    def list_sports(self) -> List[Sport]:
        """List all registered sport disciplines."""
        return self.sports_repo.list_all()

    def register_athlete(self, name: str, country: str = "Україна", age: int = 20) -> Athlete:
        """Register a new athlete after validating name and age."""
        clean_name = name.strip()
        if not clean_name:
            raise BusinessValidationError("Ім'я спортсмена не може бути порожнім.")
        if age < 5 or age > 120:
            raise BusinessValidationError(f"Неприпустимий вік спортсмена: {age}.")
        athlete = self.athletes_repo.create(clean_name, country.strip(), age)
        logger.info("Registered athlete id=%s name='%s'", athlete.id, athlete.name)
        return athlete

    def get_athlete(self, athlete_id: int) -> Athlete:
        """Fetch athlete by ID or raise EntityNotFoundError."""
        athlete = self.athletes_repo.get_by_id(athlete_id)
        if not athlete:
            raise EntityNotFoundError(f"Спортсмена ID {athlete_id} не знайдено.")
        return athlete

    def list_athletes(
        self, name_query: Optional[str] = None, country: Optional[str] = None
    ) -> List[Athlete]:
        """Search or list athletes."""
        return self.athletes_repo.list_all(name_query=name_query, country=country)

    def update_athlete(self, athlete_id: int, **fields: Any) -> Athlete:
        """Update athlete profile and invalidate dependent caches."""
        athlete = self.get_athlete(athlete_id)
        if "age" in fields and fields["age"] is not None:
            age = fields["age"]
            if age < 5 or age > 120:
                raise BusinessValidationError(f"Неприпустимий вік спортсмена: {age}.")
        if "name" in fields and fields["name"] is not None:
            fields["name"] = fields["name"].strip()
            if not fields["name"]:
                raise BusinessValidationError("Ім'я спортсмена не може бути порожнім.")
        updated = self.athletes_repo.update(athlete, **fields)
        analytics_cache.invalidate_all()
        return updated

    def delete_athlete(self, athlete_id: int) -> None:
        """Delete an athlete and invalidate analytics cache."""
        athlete = self.get_athlete(athlete_id)
        self.athletes_repo.delete(athlete)
        analytics_cache.invalidate_all()
        logger.info("Deleted athlete id=%s", athlete_id)

    def record_result(
        self,
        athlete_id: int,
        sport_id: int,
        score: float,
        category: str,
        competition_name: Optional[str] = None,
    ) -> Result:
        """Record a validated athletic result and invalidate cached discipline metrics."""
        if score <= 0:
            raise BusinessValidationError(f"Результат повинен бути більше нуля, отримано: {score}.")
        self.get_athlete(athlete_id)
        self.get_sport(sport_id)

        created = self.results_repo.create(
            athlete_id=athlete_id,
            sport_id=sport_id,
            score=score,
            category=category.strip(),
            competition_name=competition_name.strip() if competition_name else None,
        )
        analytics_cache.invalidate(sport_id)
        logger.debug("Recorded result id=%s sport_id=%s score=%s", created.id, sport_id, score)
        return created

    def list_results(self) -> List[Result]:
        """List all recorded results newest first."""
        return self.results_repo.list_all()

    def get_result(self, result_id: int) -> Result:
        """Fetch result by ID or raise EntityNotFoundError."""
        result = self.results_repo.get_by_id(result_id)
        if not result:
            raise EntityNotFoundError(f"Результат ID {result_id} не знайдено.")
        return result

    def update_result(self, result_id: int, **fields: Any) -> Result:
        """Update an existing result and invalidate its sport analytics cache."""
        result = self.get_result(result_id)
        if "score" in fields and fields["score"] is not None and fields["score"] <= 0:
            raise BusinessValidationError(f"Результат повинен бути більше нуля: {fields['score']}.")
        updated = self.results_repo.update(result, **fields)
        analytics_cache.invalidate(result.sport_id)
        return updated

    def delete_result(self, result_id: int) -> None:
        """Delete a result and invalidate its sport analytics cache."""
        result = self.get_result(result_id)
        sport_id = result.sport_id
        self.results_repo.delete(result)
        analytics_cache.invalidate(sport_id)

    def get_sport_results(
        self,
        sport_id: int,
        category: Optional[str] = None,
        min_score: Optional[float] = None,
        max_score: Optional[float] = None,
    ) -> List[Result]:
        """Filter results within a sport discipline."""
        self.get_sport(sport_id)
        return self.results_repo.filter_by_sport(sport_id, category, min_score, max_score)

    def get_sport_ranking(self, sport_id: int) -> SportRankingResponse:
        """Build ordered ranking table and vectorized summary stats for a sport."""
        sport = self.get_sport(sport_id)

        stmt = select(Result).where(Result.sport_id == sport_id).join(Result.athlete)
        if sport.is_lower_better:
            stmt = stmt.order_by(Result.score.asc())
        else:
            stmt = stmt.order_by(Result.score.desc())

        results = self.session.execute(stmt).scalars().all()
        ranking_items: List[RankedAthleteItem] = []
        scores: List[float] = []

        for idx, res in enumerate(results, start=1):
            scores.append(res.score)
            ranking_items.append(
                RankedAthleteItem(
                    rank=idx,
                    athlete_id=res.athlete_id,
                    athlete_name=res.athlete.name,
                    country=res.athlete.country,
                    score=res.score,
                    category=res.category,
                    competition=res.competition_name or "—",
                )
            )

        summary = analytics_cache.get_summary(sport_id, scores)
        best_score = scores[0] if scores else None
        avg_score = round(summary["average"], 2) if scores else 0.0

        return SportRankingResponse(
            sport_id=sport.id,
            sport_name=sport.name,
            unit=sport.unit,
            is_lower_better=sport.is_lower_better,
            total_results=len(scores),
            best_score=best_score,
            average_score=avg_score,
            ranking=ranking_items,
        )

    def get_sport_statistics(self, sport_id: int) -> SportStatisticsResponse:
        """Calculate cached NumPy statistics for a sport discipline."""
        sport = self.get_sport(sport_id)
        results = self.results_repo.filter_by_sport(sport_id)
        scores = [r.score for r in results]
        summary = analytics_cache.get_summary(sport_id, scores)

        return SportStatisticsResponse(
            sport_id=sport.id,
            sport_name=sport.name,
            unit=sport.unit,
            total_results=int(summary["count"]),
            avg_score=round(summary["average"], 2),
            min_score=summary["minimum"],
            max_score=summary["maximum"],
            std_score=round(summary["std"], 2),
        )
