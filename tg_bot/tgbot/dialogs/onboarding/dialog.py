"""Окна анкеты клиента."""

from operator import itemgetter

from aiogram_dialog import Dialog, Window
from aiogram_dialog.widgets.input import TextInput
from aiogram_dialog.widgets.kbd import Back, Button, Cancel, Column, Multiselect, Next
from aiogram_dialog.widgets.media import DynamicMedia
from aiogram_dialog.widgets.text import Const, Format

from tgbot.dialogs.onboarding.getters import confirm_getter, goals_getter, trainer_getter
from tgbot.dialogs.onboarding.handlers import (
    cancel_handler,
    edit_handler,
    on_confirm_handler,
    on_dialog_start_handler,
    on_field_success_handler,
    show_input_error_handler,
    to_confirm_handler,
)
from tgbot.dialogs.onboarding.states import Onboarding
from tgbot.dialogs.onboarding.texts import buttons, confirm, fields, goals, invite
from tgbot.services.onboarding import OnboardingService
from tgbot.services.onboarding.validators import height_validator, name_validator, weight_validator

onboarding_dialog = Dialog(
    Window(
        DynamicMedia("photo", when="photo"),
        Format(invite.TRAINER_NAME),
        Const(invite.TRAINER_HINT),
        Next(Const(buttons.NEXT), id="continue"),
        Cancel(Const(buttons.CANCEL)),
        state=Onboarding.trainer,
        getter=trainer_getter,
    ),
    Window(
        Const(fields.FIRST_NAME),
        TextInput(
            id="first_name",
            type_factory=name_validator,
            on_success=on_field_success_handler,
            on_error=show_input_error_handler,
        ),
        Back(Const(buttons.BACK)),
        Cancel(Const(buttons.CANCEL)),
        state=Onboarding.first_name,
    ),
    Window(
        Const(fields.LAST_NAME),
        TextInput(
            id="last_name",
            type_factory=name_validator,
            on_success=on_field_success_handler,
            on_error=show_input_error_handler,
        ),
        Back(Const(buttons.BACK)),
        Cancel(Const(buttons.CANCEL)),
        state=Onboarding.last_name,
    ),
    Window(
        Const(fields.HEIGHT),
        TextInput(
            id="height",
            type_factory=height_validator,
            on_success=on_field_success_handler,
            on_error=show_input_error_handler,
        ),
        Back(Const(buttons.BACK)),
        Cancel(Const(buttons.CANCEL)),
        state=Onboarding.height,
    ),
    Window(
        Const(fields.WEIGHT),
        TextInput(
            id="weight",
            type_factory=weight_validator,
            on_success=on_field_success_handler,
            on_error=show_input_error_handler,
        ),
        Back(Const(buttons.BACK)),
        Cancel(Const(buttons.CANCEL)),
        state=Onboarding.weight,
    ),
    Window(
        Format("{prompt}"),
        Column(
            Multiselect(
                Format(goals.SELECTED),
                Format(goals.UNSELECTED),
                id="goals",
                item_id_getter=itemgetter("id"),
                items="goals",
                type_factory=int,
                max_selected=OnboardingService.max_goals,
            )
        ),
        Button(Const(buttons.RETRY_LOAD), id="retry", when="retry"),
        Button(Const(buttons.NEXT), id="goals_next", on_click=to_confirm_handler, when="has_goals"),
        Back(Const(buttons.BACK)),
        Cancel(Const(buttons.CANCEL)),
        state=Onboarding.goals,
        getter=goals_getter,
    ),
    Window(
        Format(confirm.SUMMARY),
        Format("{save_error}", when="save_error"),
        Button(Format("{submit_label}"), id="confirm", on_click=on_confirm_handler),
        Button(Const(buttons.BACK), id="edit", on_click=edit_handler, when="editable"),
        Button(Const(buttons.CANCEL), id="cancel", on_click=cancel_handler, when="editable"),
        state=Onboarding.confirm,
        getter=confirm_getter,
    ),
    on_start=on_dialog_start_handler,
)
