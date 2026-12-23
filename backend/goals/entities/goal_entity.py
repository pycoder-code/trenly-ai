"""Сущность цели."""

from dataclasses import dataclass


@dataclass(frozen=True)
class GoalEntity:
    """Название цели из каталога."""

    id: int
    name: str
