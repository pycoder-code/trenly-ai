"""Команда сохранения анкеты."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class ClientCreateDto:
    """Пачка ответов анкеты и код тренера."""

    telegram_user_id: int
    telegram_username: str
    first_name: str
    last_name: str
    height: int
    weight: Decimal
    goal_ids: set[int]
    invite_code: str
    idempotency_key: str
