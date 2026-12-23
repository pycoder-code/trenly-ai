"""Подбор свободного кода приглашения тренера."""

import secrets
import string

from trainers.repositories import TrainerRepository


class TrainerInviteTokenService:
    """Подбирает код, которого ещё нет у тренеров."""

    def run(self) -> str:
        """Возвращает свободный код приглашения."""
        repository = TrainerRepository()
        token = self.new_invite_token()
        while repository.has_invite_token(token):
            token = self.new_invite_token()
        return token

    @staticmethod
    def new_invite_token() -> str:
        """Генерирует случайный код приглашения из шести букв и цифр."""
        invite_token_alphabet = string.ascii_letters + string.digits
        invite_token_length = 6

        return ''.join(secrets.choice(invite_token_alphabet) for _ in range(invite_token_length))
