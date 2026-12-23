"""Порядок регистрации команд и диалогов."""

from tgbot.dialogs.onboarding.dialog import onboarding_dialog
from tgbot.handlers.start import start_router

routers = (start_router, onboarding_dialog)
