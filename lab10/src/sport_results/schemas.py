"""Pydantic v2 request, response, health, and analytics schemas."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    """Health check payload for container orchestration and monitoring."""

    status: str = Field(..., description="Service health state")
    environment: str = Field(..., description="Active runtime environment")
    app: str = Field(..., description="Application name")
    version: str = Field(..., description="Package semantic version")
    database: str = Field(..., description="Database connectivity state")


class SportBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=100, description="Назва дисципліни")
    unit: str = Field(..., min_length=1, max_length=50, description="Одиниця вимірювання")
    is_lower_better: bool = Field(
        False, description="True, якщо менший результат є кращим (біг, плавання)"
    )


class SportCreate(SportBase):
    pass


class SportResponse(SportBase):
    id: int = Field(..., description="Унікальний ідентифікатор виду спорту")

    model_config = ConfigDict(from_attributes=True)


class AthleteBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=150, description="Повне ім'я спортсмена")
    country: str = Field("Україна", min_length=2, max_length=100, description="Країна або клуб")
    age: int = Field(..., ge=5, le=120, description="Вік спортсмена (від 5 до 120 років)")


class AthleteCreate(AthleteBase):
    pass


class AthleteUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=150, description="Нове ім'я")
    country: Optional[str] = Field(None, min_length=2, max_length=100, description="Нова країна")
    age: Optional[int] = Field(None, ge=5, le=120, description="Новий вік")


class AthleteResponse(AthleteBase):
    id: int = Field(..., description="Унікальний ідентифікатор спортсмена")

    model_config = ConfigDict(from_attributes=True)


class ResultBase(BaseModel):
    athlete_id: int = Field(..., gt=0, description="ID спортсмена")
    sport_id: int = Field(..., gt=0, description="ID виду спорту")
    score: float = Field(..., gt=0.0, description="Числовий показник результату (> 0)")
    category: str = Field(..., min_length=2, max_length=50, description="Категорія")
    competition_name: Optional[str] = Field(None, max_length=200, description="Назва турніру")


class ResultCreate(ResultBase):
    pass


class ResultUpdate(BaseModel):
    score: Optional[float] = Field(None, gt=0.0, description="Оновлений результат")
    category: Optional[str] = Field(None, min_length=2, max_length=50, description="Категорія")
    competition_name: Optional[str] = Field(None, max_length=200, description="Назва турніру")


class ResultResponse(ResultBase):
    id: int = Field(..., description="Унікальний ідентифікатор результату")
    created_at: datetime = Field(..., description="Дата та час фіксації виступу")

    model_config = ConfigDict(from_attributes=True)


class RankedAthleteItem(BaseModel):
    rank: int = Field(..., description="Місце в турнірній таблиці")
    athlete_id: int = Field(..., description="ID спортсмена")
    athlete_name: str = Field(..., description="Ім'я спортсмена")
    country: str = Field(..., description="Країна атлета")
    score: float = Field(..., description="Результат")
    category: str = Field(..., description="Категорія")
    competition: str = Field(..., description="Змагання")


class SportRankingResponse(BaseModel):
    sport_id: int = Field(..., description="ID дисципліни")
    sport_name: str = Field(..., description="Назва виду спорту")
    unit: str = Field(..., description="Одиниця вимірювання")
    is_lower_better: bool = Field(..., description="Критерій першості")
    total_results: int = Field(..., description="Кількість зафіксованих результатів")
    best_score: Optional[float] = Field(None, description="Найкращий результат у дисципліні")
    average_score: float = Field(..., description="Середній результат учасників")
    ranking: List[RankedAthleteItem] = Field(..., description="Відсортована турнірна таблиця")


class SportStatisticsResponse(BaseModel):
    sport_id: int = Field(..., description="ID виду спорту")
    sport_name: str = Field(..., description="Назва виду спорту")
    unit: str = Field(..., description="Одиниця вимірювання")
    total_results: int = Field(..., description="Кількість залікових виступів")
    avg_score: float = Field(..., description="Середній бал")
    min_score: float = Field(..., description="Мінімальний показник")
    max_score: float = Field(..., description="Максимальний показник")
    std_score: float = Field(0.0, description="Стандартне відхилення")


class BatchRankingsRequest(BaseModel):
    sport_ids: List[int] = Field(
        ...,
        min_length=1,
        max_length=20,
        description="Список ID видів спорту для отримання рейтингів",
    )


class BatchRankingsResponse(BaseModel):
    total_requested: int = Field(..., description="Кількість запитаних дисциплін")
    successful: int = Field(..., description="Кількість успішно отриманих рейтингів")
    rankings: List[SportRankingResponse] = Field(..., description="Список отриманих рейтингів")
