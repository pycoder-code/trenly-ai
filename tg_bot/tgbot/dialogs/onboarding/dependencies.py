"""Зависимости диалога подключения клиента."""

from collections.abc import Awaitable, Callable
from functools import wraps

from aiogram.types import CallbackQuery
from aiogram_dialog import DialogManager
from aiogram_dialog.widgets.kbd import Button

from tgbot.services.onboarding import OnboardingService


def inject_onboarding_service(
    handler: Callable[[CallbackQuery, Button, DialogManager, OnboardingService], Awaitable[None]],
) -> Callable[[CallbackQuery, Button, DialogManager], Awaitable[None]]:
    """Передаёт обработчику кнопки сервис из контекста текущего события."""

    @wraps(handler)
    async def wrapper(callback: CallbackQuery, button: Button, manager: DialogManager) -> None:
        """Сохраняет сигнатуру вызова кнопки aiogram_dialog."""
        await handler(callback, button, manager, manager.middleware_data["onboarding_service"])

    return wrapper
