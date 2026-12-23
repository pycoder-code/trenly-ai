"""Схема Bearer в OpenAPI."""

from config.authentication.bot_service_token_authentication import BotServiceTokenAuthentication
from config.authentication.trainer_token_authentication import TrainerTokenAuthentication
from drf_spectacular.extensions import OpenApiAuthenticationExtension


class TrainerTokenScheme(OpenApiAuthenticationExtension):
    """Показывает в схеме, что кабинет ждёт заголовок Authorization: Bearer."""

    target_class = TrainerTokenAuthentication
    name = 'Bearer'

    def get_security_definition(self, auto_schema):
        """Описание схемы Bearer для OpenAPI."""
        return {'type': 'http', 'scheme': 'bearer'}


class BotServiceTokenScheme(OpenApiAuthenticationExtension):
    """Показывает в схеме сервисный токен бота."""

    target_class = BotServiceTokenAuthentication
    name = 'BotService'

    def get_security_definition(self, auto_schema):
        """Описание сервисного токена для OpenAPI."""
        return {'type': 'http', 'scheme': 'bearer'}
