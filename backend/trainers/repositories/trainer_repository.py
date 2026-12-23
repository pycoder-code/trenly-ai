"""Хранение и чтение тренера."""

from trainers.entities import TrainerEntity, TrainerStatus
from trainers.models import Trainer


class TrainerRepository:
    """Переводит строку тренера в сущность."""

    def has_invite_token(self, invite_token: str) -> bool:
        """Проверяет, занят ли код приглашения тренером с любым статусом."""
        return Trainer.objects.filter(invite_token=invite_token).exists()

    def get_by_id(self, trainer_id: int) -> TrainerEntity | None:
        """Тренер по идентификатору или пусто."""
        row = Trainer.objects.filter(pk=trainer_id).first()
        if row is None:
            return None
        return self._to_entity(row)

    def get_by_phone(self, phone: str) -> TrainerEntity | None:
        """Тренер по телефону."""
        row = Trainer.objects.filter(phone=phone).first()
        if row is None:
            return None
        return self._to_entity(row)

    def get_by_invite_token(self, invite_token: str, *, for_update: bool = False) -> TrainerEntity | None:
        """Активный тренер по коду приглашения."""
        rows = Trainer.objects.filter(invite_token=invite_token, status=TrainerStatus.ACTIVE)
        if for_update:
            rows = rows.select_for_update()
        row = rows.first()
        if row is None:
            return None
        return self._to_entity(row)

    def _to_entity(self, row: Trainer) -> TrainerEntity:
        """Строка таблицы как сущность тренера."""
        return TrainerEntity(
            id=row.pk,
            phone=row.phone,
            password_hash=row.password,
            first_name=row.first_name,
            last_name=row.last_name,
            photo=row.photo.name or '',
            status=TrainerStatus(row.status),
            invite_token=row.invite_token,
        )
