"""Состояния анкеты клиента."""

from aiogram.fsm.state import State, StatesGroup


class Onboarding(StatesGroup):
    """Шаги от карточки тренера до подтверждения."""

    trainer = State()
    first_name = State()
    last_name = State()
    height = State()
    weight = State()
    goals = State()
    confirm = State()
