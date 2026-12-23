"""Запуск бота через polling."""

import asyncio

import httpx
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.base import DefaultKeyBuilder
from aiogram.fsm.storage.redis import RedisStorage
from aiogram_dialog import setup_dialogs
from infrastructure.api.client import TrenlyApi
from tgbot.config import Settings
from tgbot.routers import routers
from tgbot.services.onboarding import OnboardingService


def build_dispatcher(settings: Settings, onboarding_service: OnboardingService) -> Dispatcher:
    """Диспетчер с Redis для окон диалога."""
    storage = RedisStorage.from_url(settings.redis_url, key_builder=DefaultKeyBuilder(with_destiny=True))
    dispatcher = Dispatcher(storage=storage, onboarding_service=onboarding_service)
    dispatcher.include_routers(*routers)
    setup_dialogs(dispatcher)
    return dispatcher


async def run(
    settings: Settings | None = None,
    *,
    bot: Bot | None = None,
    dispatcher: Dispatcher | None = None,
):
    """Собирает процесс и доходит до polling."""
    settings = settings or Settings.from_env()
    async with httpx.AsyncClient(
        base_url=settings.api_url,
        timeout=20.0,
        headers={"Authorization": f"Bearer {settings.service_token}", "Accept": "application/json"},
    ) as client:
        polling_bot = bot or Bot(settings.bot_token)
        polling = dispatcher or build_dispatcher(settings, OnboardingService(TrenlyApi(client)))
        await polling.start_polling(polling_bot)


def main() -> None:
    """Точка входа локального процесса."""
    asyncio.run(run())


if __name__ == "__main__":
    main()
