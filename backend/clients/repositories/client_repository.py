"""Чтение клиентов из базы."""

from decimal import Decimal

from django.db.models import Q
from goals.repositories import GoalRepository

from clients.entities import ClientEntity
from clients.models import Client


class ClientRepository:
    """Переводит строки клиентов в сущности."""

    def list_for_trainer(self, trainer_id: int) -> list[ClientEntity]:
        """Клиенты тренера, от старых к новым."""
        rows = Client.objects.filter(trainer_id=trainer_id).prefetch_related('goals').order_by('created_at', 'id')
        return [self._to_entity(row) for row in rows]

    def create(
        self,
        *,
        trainer_id: int,
        telegram_user_id: int,
        telegram_username: str,
        first_name: str,
        last_name: str,
        height: int,
        weight: Decimal,
        goal_ids: list[int],
        idempotency_key: str,
    ) -> None:
        """Создаёт клиента и записывает выбранные цели."""
        row = Client.objects.create(
            trainer_id=trainer_id,
            telegram_user_id=telegram_user_id,
            telegram_username=telegram_username,
            first_name=first_name,
            last_name=last_name,
            height=height,
            weight=weight,
            idempotency_key=idempotency_key,
        )
        row.goals.set(goal_ids)

    def find_registration(self, key: str, telegram_user_id: int) -> tuple[str | None, int] | None:
        """Ищет существующую анкету по ключу или пользователю одним запросом."""
        return (
            Client.objects.filter(Q(idempotency_key=key) | Q(telegram_user_id=telegram_user_id))
            .values_list('idempotency_key', 'telegram_user_id')
            .first()
        )

    def _to_entity(self, row: Client) -> ClientEntity:
        """Строка таблицы как сущность клиента."""
        return ClientEntity(
            id=row.pk,
            trainer_id=row.trainer_id,
            telegram_user_id=row.telegram_user_id,
            telegram_username=row.telegram_username,
            first_name=row.first_name,
            last_name=row.last_name,
            phone=row.phone,
            height=row.height,
            weight=row.weight,
            active=row.active,
            goals=tuple(GoalRepository.sorted_entities(row.goals.all())),
        )
