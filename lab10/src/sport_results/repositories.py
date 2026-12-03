"""Persistence layer repositories for Sport, Athlete, and Result entities."""

from typing import Any, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from sport_results.models import Athlete, Result, Sport


class SportRepository:
    """Repository managing Sport records."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, name: str, unit: str, is_lower_better: bool = False) -> Sport:
        """Persist a new sport discipline."""
        sport = Sport(name=name, unit=unit, is_lower_better=is_lower_better)
        self.session.add(sport)
        self.session.commit()
        self.session.refresh(sport)
        return sport

    def get_by_id(self, sport_id: int) -> Optional[Sport]:
        """Return sport by primary key or None."""
        stmt = select(Sport).where(Sport.id == sport_id)
        return self.session.execute(stmt).scalar_one_or_none()

    def get_by_name(self, name: str) -> Optional[Sport]:
        """Return sport by exact name or None."""
        stmt = select(Sport).where(Sport.name == name)
        return self.session.execute(stmt).scalar_one_or_none()

    def list_all(self) -> List[Sport]:
        """List all sports sorted alphabetically."""
        stmt = select(Sport).order_by(Sport.name)
        return list(self.session.execute(stmt).scalars().all())

    def update(self, sport: Sport, **fields: Any) -> Sport:
        """Apply partial field updates to a sport record."""
        for key, value in fields.items():
            if value is not None and hasattr(sport, key):
                setattr(sport, key, value)
        self.session.commit()
        self.session.refresh(sport)
        return sport

    def delete(self, sport: Sport) -> None:
        """Delete a sport record."""
        self.session.delete(sport)
        self.session.commit()


class AthleteRepository:
    """Repository managing Athlete records."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, name: str, country: str = "Україна", age: int = 20) -> Athlete:
        """Persist a new athlete."""
        athlete = Athlete(name=name, country=country, age=age)
        self.session.add(athlete)
        self.session.commit()
        self.session.refresh(athlete)
        return athlete

    def get_by_id(self, athlete_id: int) -> Optional[Athlete]:
        """Return athlete by primary key or None."""
        stmt = select(Athlete).where(Athlete.id == athlete_id)
        return self.session.execute(stmt).scalar_one_or_none()

    def list_all(
        self, name_query: Optional[str] = None, country: Optional[str] = None
    ) -> List[Athlete]:
        """List athletes with optional case-insensitive filters."""
        stmt = select(Athlete)
        if name_query:
            stmt = stmt.where(Athlete.name.ilike(f"%{name_query}%"))
        if country:
            stmt = stmt.where(Athlete.country.ilike(f"%{country}%"))
        stmt = stmt.order_by(Athlete.name)
        return list(self.session.execute(stmt).scalars().all())

    def update(self, athlete: Athlete, **fields: Any) -> Athlete:
        """Apply partial field updates to an athlete record."""
        for key, value in fields.items():
            if value is not None and hasattr(athlete, key):
                setattr(athlete, key, value)
        self.session.commit()
        self.session.refresh(athlete)
        return athlete

    def delete(self, athlete: Athlete) -> None:
        """Delete an athlete record."""
        self.session.delete(athlete)
        self.session.commit()


class ResultRepository:
    """Repository managing athletic Result records."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def create(
        self,
        athlete_id: int,
        sport_id: int,
        score: float,
        category: str,
        competition_name: Optional[str] = None,
    ) -> Result:
        """Persist a new sports result."""
        result = Result(
            athlete_id=athlete_id,
            sport_id=sport_id,
            score=score,
            category=category,
            competition_name=competition_name,
        )
        self.session.add(result)
        self.session.commit()
        self.session.refresh(result)
        return result

    def get_by_id(self, result_id: int) -> Optional[Result]:
        """Return result by primary key or None."""
        stmt = select(Result).where(Result.id == result_id)
        return self.session.execute(stmt).scalar_one_or_none()

    def list_all(self) -> List[Result]:
        """List all results ordered newest first."""
        stmt = select(Result).order_by(Result.id.desc())
        return list(self.session.execute(stmt).scalars().all())

    def filter_by_sport(
        self,
        sport_id: int,
        category: Optional[str] = None,
        min_score: Optional[float] = None,
        max_score: Optional[float] = None,
    ) -> List[Result]:
        """Filter results for a discipline by category and score bounds."""
        stmt = select(Result).where(Result.sport_id == sport_id)
        if category:
            stmt = stmt.where(Result.category.ilike(f"%{category}%"))
        if min_score is not None:
            stmt = stmt.where(Result.score >= min_score)
        if max_score is not None:
            stmt = stmt.where(Result.score <= max_score)
        stmt = stmt.order_by(Result.score)
        return list(self.session.execute(stmt).scalars().all())

    def update(self, result: Result, **fields: Any) -> Result:
        """Apply partial field updates to a result record."""
        for key, value in fields.items():
            if value is not None and hasattr(result, key):
                setattr(result, key, value)
        self.session.commit()
        self.session.refresh(result)
        return result

    def delete(self, result: Result) -> None:
        """Delete a result record."""
        self.session.delete(result)
        self.session.commit()
