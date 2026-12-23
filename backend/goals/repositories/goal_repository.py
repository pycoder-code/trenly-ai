"""Чтение целей из базы."""

from collections.abc import Iterable

from goals.entities import GoalEntity
from goals.models import Goal


class GoalRepository:
    """Переводит строки каталога в сущности."""

    def fetch_list(self) -> list[GoalEntity]:
        """Все цели по названию."""
        return self.sorted_entities(Goal.objects.filter(active=True))

    def lock_active_by_ids(self, goal_ids: set[int]) -> list[GoalEntity]:
        """Блокирует выбранные активные цели в порядке их идентификаторов."""
        return [
            self._to_entity(row)
            for row in Goal.objects.select_for_update().filter(pk__in=goal_ids, active=True).order_by('pk')
        ]

    @classmethod
    def sorted_entities(cls, rows: Iterable[Goal]) -> list[GoalEntity]:
        """Сортирует цели по названию и возвращает сущности."""
        return [cls._to_entity(row) for row in sorted(rows, key=str)]

    @staticmethod
    def _to_entity(row: Goal) -> GoalEntity:
        """Строка таблицы как сущность цели."""
        return GoalEntity(id=row.pk, name=row.get_name_display())
