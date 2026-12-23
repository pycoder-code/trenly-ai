"""Команда карточки тренера по коду приглашения."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TrainerInviteDetailDto:
    """Код из ссылки приглашения."""

    code: str
