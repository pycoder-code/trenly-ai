"""Сценарий каталога целей."""
from goals.entities import GoalEntity
from goals.repositories import GoalRepository


class GoalListService:
    """Возвращает общий каталог целей."""

    def run(self) -> list[GoalEntity]:
        """Все цели по названию. Пустой каталог даёт пустой список."""
        return GoalRepository().fetch_list()
