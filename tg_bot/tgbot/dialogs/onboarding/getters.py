"""Данные для отображения в окнах анкеты."""

from aiogram.enums import ContentType
from aiogram_dialog import DialogManager
from aiogram_dialog.api.entities import MediaAttachment

from tgbot.dialogs.onboarding.texts import buttons
from tgbot.dialogs.onboarding.texts.goals import CHOOSE_GOALS, EMPTY_GOALS, GOALS_ERROR
from tgbot.services.onboarding import OnboardingService, OnboardingUnavailableError


def trainer_media(url: str | None):
    """Фото тренера по адресу или пусто, если адреса нет."""
    if not url:
        return None
    return MediaAttachment(ContentType.PHOTO, url=url)


async def trainer_getter(dialog_manager: DialogManager, **kwargs):
    """Имя, фамилия и фото для первого окна."""
    data = dialog_manager.dialog_data
    return {
        "first_name": data["trainer_first_name"],
        "last_name": data["trainer_last_name"],
        "photo": trainer_media(data.get("photo")),
    }


async def goals_getter(dialog_manager: DialogManager, onboarding_service: OnboardingService, **kwargs):
    """Отличает пустой каталог от временной ошибки загрузки."""
    data = dialog_manager.dialog_data
    try:
        catalog = await onboarding_service.ensure_goals(data)
    except OnboardingUnavailableError:
        return {"goals": [], "prompt": GOALS_ERROR, "has_goals": False, "retry": True}
    return {
        "goals": catalog,
        "prompt": CHOOSE_GOALS if catalog else EMPTY_GOALS,
        "has_goals": bool(catalog),
        "retry": False,
    }


async def confirm_getter(dialog_manager: DialogManager, onboarding_service: OnboardingService, **kwargs):
    """Подготавливает сводку и доступные действия перед отправкой."""
    data = dialog_manager.dialog_data
    pending = onboarding_service.needs_retry(data)
    names = [goal["name"] for goal in data["goals"] if goal["id"] in data["goal_ids"]]
    return {
        "trainer": f"{data['trainer_first_name']} {data['trainer_last_name']}",
        "client": f"{data['first_name']} {data['last_name']}",
        "height": data["height"],
        "weight": data["weight"].replace(".", ","),
        "goals": ", ".join(names),
        "save_error": data.get("save_error"),
        "editable": onboarding_service.can_edit(data),
        "submit_label": buttons.RETRY_SUBMIT if pending else buttons.CONFIRM,
    }
