"""Инициализация анкеты, ввод и переходы между окнами."""

from collections.abc import Mapping

from aiogram.types import CallbackQuery, Message
from aiogram_dialog import DialogManager
from aiogram_dialog.widgets.input import ManagedTextInput
from aiogram_dialog.widgets.kbd import Button, ManagedMultiselect

from tgbot.dialogs.onboarding.dependencies import inject_onboarding_service
from tgbot.dialogs.onboarding.states import Onboarding
from tgbot.dialogs.onboarding.texts.confirm import SAVE_ERRORS, SAVED
from tgbot.dialogs.onboarding.texts.fields import INPUT_ERRORS
from tgbot.dialogs.onboarding.texts.goals import CHOOSE_GOALS
from tgbot.services.onboarding import OnboardingService


async def on_dialog_start_handler(start_data: Mapping[str, object], manager: DialogManager) -> None:
    """Копирует исходные данные один раз при открытии анкеты."""
    manager.dialog_data.update(start_data)


async def on_field_success_handler(
    message: Message,
    widget: ManagedTextInput,
    manager: DialogManager,
    value: str | int,
) -> None:
    """Сохраняет проверенный ответ по идентификатору поля."""
    manager.dialog_data[widget.widget_id] = value
    await manager.next()


async def show_input_error_handler(
    message: Message, widget: ManagedTextInput, manager: DialogManager, error: ValueError
):
    """Подсказывает допустимый формат и оставляет клиента на текущем шаге."""
    await message.answer(INPUT_ERRORS[widget.widget_id])


@inject_onboarding_service
async def to_confirm_handler(
    callback: CallbackQuery, button: Button, manager: DialogManager, service: OnboardingService
) -> None:
    """Переносит выбранные цели в анкету перед подтверждением."""
    goals: ManagedMultiselect[int] | None = manager.find("goals")
    if goals is None:
        raise RuntimeError("В диалоге анкеты отсутствует виджет goals")
    if not service.select_goals(manager.dialog_data, goals.get_checked()):
        await callback.answer(CHOOSE_GOALS, show_alert=True)
        return
    await manager.switch_to(Onboarding.confirm)


@inject_onboarding_service
async def edit_handler(
    callback: CallbackQuery, button: Button, manager: DialogManager, service: OnboardingService
) -> None:
    """Разрешает редактировать только анкету без незавершённой отправки."""
    if service.can_edit(manager.dialog_data):
        manager.dialog_data.pop("save_error", None)
        await manager.back()


@inject_onboarding_service
async def cancel_handler(
    callback: CallbackQuery, button: Button, manager: DialogManager, service: OnboardingService
) -> None:
    """Завершает анкету до отправки."""
    if service.can_edit(manager.dialog_data):
        await manager.done()


@inject_onboarding_service
async def on_confirm_handler(
    callback: CallbackQuery, button: Button, manager: DialogManager, service: OnboardingService
) -> None:
    """Завершает анкету только после подтверждения API."""
    result = await service.submit_draft(manager.dialog_data)
    if result.created:
        if callback.message is None:
            await callback.answer(SAVED)
        else:
            await callback.message.answer(SAVED)
    if result.completed:
        await manager.done()
        return
    manager.dialog_data["save_error"] = SAVE_ERRORS[result.value]
