"""Получение профиля и ссылки-приглашения текущего тренера."""

from django.conf import settings

from trainers.dto import TrainerDetailDto
from trainers.entities import TrainerEntity
from trainers.repositories import TrainerRepository


class TrainerDetailService:
    """Возвращает тренера из токена доступа."""

    def run(self, params: TrainerDetailDto) -> TrainerEntity | None:
        """Возвращает тренера со ссылкой-приглашением, если тренер существует."""
        trainer = TrainerRepository().get_by_id(params.trainer_id)
        if trainer is not None:
            trainer.set_invite_link(settings.TELEGRAM_BOT_USERNAME)
        return trainer
