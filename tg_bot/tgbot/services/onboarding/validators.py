"""Правила заполнения анкеты клиента."""

import re
from decimal import Decimal

from .constants import MAX_GOALS, MIN_GOALS
from .schemas import Goal

WEIGHT_PATTERN = re.compile(r"\d+(?:\.\d)?")


def name_validator(raw: str) -> str:
    """Имя или фамилия после удаления пробелов по краям."""
    value = raw.strip()
    if not value or len(value) > 150:
        raise ValueError
    return value


def height_validator(raw: str) -> int:
    """Рост в сантиметрах, целое число больше нуля."""
    text = raw.strip()
    if not text.isdecimal():
        raise ValueError

    value = int(text)

    if not 0 < value <= 32767:
        raise ValueError
    return value


def weight_validator(raw: str) -> str:
    """Проверяет вес и возвращает его без лишних нулей перед целой частью."""
    text = raw.strip().replace(",", ".")
    if not WEIGHT_PATTERN.fullmatch(text):
        raise ValueError

    value = Decimal(text)
    if not Decimal("0.1") <= value <= Decimal("9999.9"):
        raise ValueError
    return str(value)


def goals_validator(goal_ids: list[int], catalog: list[Goal]) -> bool:
    """Проверяет количество, уникальность и доступность выбранных целей."""
    if not MIN_GOALS <= len(goal_ids) <= MAX_GOALS:
        return False
    selected = set(goal_ids)
    return len(selected) == len(goal_ids) and selected.issubset(goal["id"] for goal in catalog)
