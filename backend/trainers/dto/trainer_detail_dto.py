"""Команда чтения текущего тренера."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TrainerDetailDto:
    """Идентификатор текущего тренера."""

    trainer_id: int
