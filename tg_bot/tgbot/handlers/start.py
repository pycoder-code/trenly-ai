"""Запуск анкеты по приглашению."""

from aiogram import Router
from aiogram.filters import CommandObject, CommandStart
from aiogram.types import Message
from aiogram_dialog import DialogManager, StartMode

from tgbot.dialogs.onboarding.states import Onboarding
from tgbot.dialogs.onboarding.texts.invite import ASK_LINK, INVITE_ERROR
from tgbot.services.onboarding import OnboardingService, OnboardingUnavailableError

start_router = Router(name="start")


async def on_start_handler(
    message: Message, command: CommandObject, dialog_manager: DialogManager, onboarding_service: OnboardingService
):
    """Сохраняет незавершённую отправку или открывает анкету по приглашению."""
    if dialog_manager.has_context() and onboarding_service.needs_retry(dialog_manager.dialog_data):
        await dialog_manager.show()
        return

    code = (command.args or "").strip()
    user = message.from_user
    if user is None:
        return
    try:
        questionnaire = await onboarding_service.open_invite(code, user.id, user.username or "")
    except OnboardingUnavailableError:
        await message.answer(INVITE_ERROR)
        return
    if questionnaire is None:
        await message.answer(ASK_LINK)
        return
    await dialog_manager.start(Onboarding.trainer, mode=StartMode.RESET_STACK, data=questionnaire)


start_router.message.register(on_start_handler, CommandStart())
