"""Сериализуемые данные анкеты."""

from typing import TypedDict

from .enums import SubmissionStatus


class Goal(TypedDict):
    """Цель в черновике."""

    id: int
    name: str


class OnboardingDraft(TypedDict):
    """Данные анкеты между шагами диалога."""

    telegram_user_id: int
    telegram_username: str

    invite_code: str
    trainer_first_name: str
    trainer_last_name: str
    photo: str | None

    first_name: str
    last_name: str
    height: int | None
    weight: str | None

    goals: list[Goal] | None
    goal_ids: list[int]

    idempotency_key: str
    submission_status: SubmissionStatus
