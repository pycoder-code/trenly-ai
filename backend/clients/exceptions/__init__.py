"""Ошибки регистрации клиента."""

from .client_create_error import ClientCreateError
from .trainer_unavailable_error import TrainerUnavailableError

__all__ = ["ClientCreateError", "TrainerUnavailableError"]
