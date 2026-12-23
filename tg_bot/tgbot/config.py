"""Настройки процесса бота."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """Токен Telegram, адрес API, сервисный токен и Redis."""

    bot_token: str
    api_url: str
    service_token: str
    redis_url: str

    @classmethod
    def from_env(cls) -> Settings:
        """Читает настройки из окружения."""
        bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
        service_token = os.environ.get("BOT_SERVICE_TOKEN", "").strip()
        if not bot_token or not service_token:
            raise RuntimeError("Нужны TELEGRAM_BOT_TOKEN и BOT_SERVICE_TOKEN.")
        return cls(
            bot_token=bot_token,
            api_url=os.environ.get("TRENLY_API_URL", "http://localhost:8000").rstrip("/"),
            service_token=service_token,
            redis_url=os.environ.get("REDIS_URL", "redis://localhost:6379/0"),
        )
