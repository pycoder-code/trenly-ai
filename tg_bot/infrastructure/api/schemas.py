"""Контракты внутреннего API бота."""

from typing import Annotated

from pydantic import BaseModel, Field, HttpUrl, PositiveInt, StringConstraints

TrainerName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]


class ErrorResponse(BaseModel):
    """Описание ошибки внутреннего API."""

    detail: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class TrainerInviteResponse(BaseModel):
    """Карточка активного тренера."""

    id: PositiveInt
    first_name: TrainerName
    last_name: TrainerName
    photo: HttpUrl | None = None


class GoalResponse(BaseModel):
    """Активная цель из каталога."""

    id: PositiveInt
    name: str = Field(min_length=1)


class ClientCreateRequest(BaseModel):
    """Все ответы анкеты для одной попытки сохранения."""

    telegram_user_id: int
    telegram_username: str
    first_name: str
    last_name: str
    height: int
    weight: str
    goal_ids: list[int]
    invite_code: str
    idempotency_key: str
