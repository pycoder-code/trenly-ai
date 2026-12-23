"""Сущность тренера и его состояние."""

from dataclasses import dataclass
from enum import StrEnum


class TrainerStatus(StrEnum):
    """Тренер активен или заблокирован."""

    ACTIVE = 'active'
    BLOCKED = 'blocked'


@dataclass
class TrainerEntity:
    """Учётная запись тренера кабинета."""

    id: int
    phone: str
    password_hash: str
    first_name: str
    last_name: str
    photo: str
    status: TrainerStatus
    invite_token: str
    invite_link: str | None = None

    def set_invite_link(self, bot_username: str) -> None:
        """Готовая ссылка, которой тренер открывает бота клиенту."""
        self.invite_link = f'https://t.me/{bot_username}?start={self.invite_token}'

    @property
    def is_active(self) -> bool:
        """Тренер не заблокирован."""
        return self.status is TrainerStatus.ACTIVE
