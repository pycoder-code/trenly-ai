"""Проверка сервисного токена бота."""

import hashlib
import hmac

from common.constants import INVALID_CREDENTIALS
from django.conf import settings
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed


class BotPrincipal:
    """Вызов внутреннего API от процесса бота."""

    is_authenticated = True
    is_anonymous = False

    def __init__(self) -> None:
        """У бота нет строки тренера."""
        self.pk = None
        self.id = None


class BotServiceTokenAuthentication(BaseAuthentication):
    """Пускает только запрос с сервисным токеном бота."""

    def authenticate(self, request):
        """Бот по заголовку Bearer или пусто, если заголовка нет."""
        header = request.headers.get('Authorization', '')
        if not header:
            return None
        scheme, _, token = header.partition(' ')
        if scheme != 'Bearer' or not token:
            raise AuthenticationFailed(INVALID_CREDENTIALS)
        expected = settings.BOT_SERVICE_TOKEN
        if not expected or not _same_secret(token, expected):
            raise AuthenticationFailed(INVALID_CREDENTIALS)
        return BotPrincipal(), token

    def authenticate_header(self, request):
        """Схема, которую бот должен прислать после отказа."""
        return 'Bearer'


def _same_secret(token: str, expected: str) -> bool:
    """Сравнивает секреты так, чтобы длина и значение не ускоряли подбор."""
    actual_hash = hashlib.sha256(token.encode()).digest()
    expected_hash = hashlib.sha256(expected.encode()).digest()
    return hmac.compare_digest(actual_hash, expected_hash)
