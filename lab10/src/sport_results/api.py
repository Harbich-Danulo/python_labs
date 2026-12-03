"""FastAPI REST API application for Sports Results Management (Variant 9)."""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator, List, Optional

from fastapi import Depends, FastAPI, Query, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from sport_results import __version__
from sport_results.config import get_settings
from sport_results.database import get_session, init_db
from sport_results.external_api import ExternalServiceError
from sport_results.logging_config import configure_logging
from sport_results.models import Athlete, Result, Sport
from sport_results.schemas import (
    AthleteCreate,
    AthleteResponse,
    AthleteUpdate,
    BatchRankingsRequest,
    BatchRankingsResponse,
    HealthResponse,
    ResultCreate,
    ResultResponse,
    ResultUpdate,
    SportCreate,
    SportRankingResponse,
    SportResponse,
    SportStatisticsResponse,
)
from sport_results.services import (
    BusinessValidationError,
    ConflictError,
    EntityNotFoundError,
    SportsService,
)

settings = get_settings()
configure_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    """Initialize database schema on startup and emit lifecycle logs."""
    current_settings = get_settings()
    configure_logging(current_settings.log_level)
    init_db()
    logger.info(
        "%s v%s started in '%s' environment",
        current_settings.app_name,
        __version__,
        current_settings.environment,
    )
    yield
    logger.info("%s shutting down", current_settings.app_name)


app = FastAPI(
    title=settings.app_name,
    description=(
        "Production-ready REST API для обліку та аналізу спортивних результатів (Варіант 9)"
    ),
    version=__version__,
    lifespan=lifespan,
)


@app.exception_handler(EntityNotFoundError)
async def entity_not_found_handler(_request: Request, exc: EntityNotFoundError) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)})


@app.exception_handler(BusinessValidationError)
async def business_validation_handler(
    _request: Request, exc: BusinessValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": str(exc)},
    )


@app.exception_handler(ConflictError)
async def conflict_handler(_request: Request, exc: ConflictError) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": str(exc)})


@app.exception_handler(ExternalServiceError)
async def external_service_handler(_request: Request, exc: ExternalServiceError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_504_GATEWAY_TIMEOUT,
        content={"detail": str(exc)},
    )


@app.get("/", tags=["System"])
async def root() -> dict[str, str]:
    """Return service banner and documentation endpoints."""
    active_settings = get_settings()
    return {
        "message": f"{active_settings.app_name} is active",
        "version": __version__,
        "environment": active_settings.environment,
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health(session: Session = Depends(get_session)) -> HealthResponse:
    """Production health check verifying API readiness and database connectivity."""
    active_settings = get_settings()
    db_status = "ok"
    try:
        session.execute(text("SELECT 1"))
    except Exception as exc:
        logger.error("Database health check failed: %s", exc)
        db_status = "error"

    return HealthResponse(
        status="ok" if db_status == "ok" else "degraded",
        environment=active_settings.environment,
        app=active_settings.app_name,
        version=__version__,
        database=db_status,
    )


@app.get("/athletes", response_model=List[AthleteResponse], tags=["Athletes"])
async def list_athletes(
    name: Optional[str] = Query(None, description="Фільтр за частиною імені спортсмена"),
    country: Optional[str] = Query(None, description="Фільтр за країною"),
    session: Session = Depends(get_session),
) -> List[Athlete]:
    """List or search athletes."""
    service = SportsService(session)
    return service.list_athletes(name_query=name, country=country)


@app.post(
    "/athletes",
    response_model=AthleteResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Athletes"],
)
async def create_athlete(data: AthleteCreate, session: Session = Depends(get_session)) -> Athlete:
    """Register a new athlete."""
    service = SportsService(session)
    return service.register_athlete(name=data.name, country=data.country, age=data.age)


@app.get("/athletes/{athlete_id}", response_model=AthleteResponse, tags=["Athletes"])
async def get_athlete(athlete_id: int, session: Session = Depends(get_session)) -> Athlete:
    """Get athlete profile by ID."""
    service = SportsService(session)
    return service.get_athlete(athlete_id)


@app.patch("/athletes/{athlete_id}", response_model=AthleteResponse, tags=["Athletes"])
async def update_athlete(
    athlete_id: int, data: AthleteUpdate, session: Session = Depends(get_session)
) -> Athlete:
    """Update athlete profile fields."""
    service = SportsService(session)
    update_data = data.model_dump(exclude_unset=True)
    return service.update_athlete(athlete_id, **update_data)


@app.delete(
    "/athletes/{athlete_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Athletes"],
)
async def delete_athlete(athlete_id: int, session: Session = Depends(get_session)) -> None:
    """Delete an athlete by ID."""
    service = SportsService(session)
    service.delete_athlete(athlete_id)


@app.get("/sports", response_model=List[SportResponse], tags=["Sports"])
async def list_sports(session: Session = Depends(get_session)) -> List[Sport]:
    """List all registered sport disciplines."""
    service = SportsService(session)
    return service.list_sports()


@app.post(
    "/sports",
    response_model=SportResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Sports"],
)
async def create_sport(data: SportCreate, session: Session = Depends(get_session)) -> Sport:
    """Create a new sport discipline."""
    service = SportsService(session)
    return service.register_sport(
        name=data.name, unit=data.unit, is_lower_better=data.is_lower_better
    )


@app.get("/sports/{sport_id}", response_model=SportResponse, tags=["Sports"])
async def get_sport(sport_id: int, session: Session = Depends(get_session)) -> Sport:
    """Get a single sport discipline by ID."""
    service = SportsService(session)
    return service.get_sport(sport_id)


@app.get(
    "/sports/{sport_id}/results",
    response_model=List[ResultResponse],
    tags=["Sports"],
)
async def get_sport_results(
    sport_id: int,
    category: Optional[str] = Query(None, description="Фільтр за категорією"),
    min_score: Optional[float] = Query(None, description="Мінімальний результат"),
    max_score: Optional[float] = Query(None, description="Максимальний результат"),
    session: Session = Depends(get_session),
) -> List[Result]:
    """Search and filter results within a sport discipline."""
    service = SportsService(session)
    return service.get_sport_results(
        sport_id=sport_id, category=category, min_score=min_score, max_score=max_score
    )


@app.get(
    "/sports/{sport_id}/ranking",
    response_model=SportRankingResponse,
    tags=["Sports"],
)
async def get_sport_ranking(
    sport_id: int, session: Session = Depends(get_session)
) -> SportRankingResponse:
    """Compute ordered leaderboard, best score, and average score for a sport."""
    service = SportsService(session)
    return service.get_sport_ranking(sport_id)


@app.get(
    "/sports/{sport_id}/statistics",
    response_model=SportStatisticsResponse,
    tags=["Sports"],
)
async def get_sport_statistics(
    sport_id: int, session: Session = Depends(get_session)
) -> SportStatisticsResponse:
    """Return vectorized and cached summary statistics for a sport."""
    service = SportsService(session)
    return service.get_sport_statistics(sport_id)


@app.get("/results", response_model=List[ResultResponse], tags=["Results"])
async def list_results(session: Session = Depends(get_session)) -> List[Result]:
    """List all recorded sports results."""
    service = SportsService(session)
    return service.list_results()


@app.post(
    "/results",
    response_model=ResultResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Results"],
)
async def record_result(data: ResultCreate, session: Session = Depends(get_session)) -> Result:
    """Record a new athletic result."""
    service = SportsService(session)
    return service.record_result(
        athlete_id=data.athlete_id,
        sport_id=data.sport_id,
        score=data.score,
        category=data.category,
        competition_name=data.competition_name,
    )


@app.get("/results/{result_id}", response_model=ResultResponse, tags=["Results"])
async def get_result(result_id: int, session: Session = Depends(get_session)) -> Result:
    """Get a single sports result by ID."""
    service = SportsService(session)
    return service.get_result(result_id)


@app.patch("/results/{result_id}", response_model=ResultResponse, tags=["Results"])
async def update_result(
    result_id: int, data: ResultUpdate, session: Session = Depends(get_session)
) -> Result:
    """Update a sports result."""
    service = SportsService(session)
    update_data = data.model_dump(exclude_unset=True)
    return service.update_result(result_id, **update_data)


@app.delete(
    "/results/{result_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Results"],
)
async def delete_result(result_id: int, session: Session = Depends(get_session)) -> None:
    """Delete a sports result."""
    service = SportsService(session)
    service.delete_result(result_id)


@app.post(
    "/sports/rankings/batch",
    response_model=BatchRankingsResponse,
    tags=["Async Aggregation"],
)
async def batch_sport_rankings(
    data: BatchRankingsRequest,
    session: Session = Depends(get_session),
) -> BatchRankingsResponse:
    """Aggregate rankings for multiple sport IDs in a single request."""
    service = SportsService(session)
    rankings: List[SportRankingResponse] = []

    for sid in data.sport_ids:
        try:
            rankings.append(service.get_sport_ranking(sid))
        except EntityNotFoundError:
            continue

    return BatchRankingsResponse(
        total_requested=len(data.sport_ids),
        successful=len(rankings),
        rankings=rankings,
    )
