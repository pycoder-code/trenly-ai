"""Сценарий карточки тренера по коду приглашения."""

from trainers.dto import TrainerInviteDetailDto
from trainers.entities import TrainerEntity
from trainers.repositories import TrainerRepository


class TrainerInviteDetailService:
    """Находит тренера по коду и не создаёт клиента."""

    def run(self, params: TrainerInviteDetailDto) -> TrainerEntity | None:
        """Возвращает активного тренера по коду приглашения."""
        return TrainerRepository().get_by_invite_token(params.code)
