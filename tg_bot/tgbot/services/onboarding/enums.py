"""Состояние анкеты и результат отдельной попытки отправки."""

from enum import StrEnum, auto


class SubmissionStatus(StrEnum):
    """Состояние отправки в черновике анкеты."""

    DRAFT = "draft"
    PENDING = "pending"
    SAVED = "saved"


class SubmissionResult(StrEnum):
    """Результат сохранения анкеты."""

    ALREADY_SAVED = auto()
    EMPTY_GOALS = auto()
    INCOMPLETE = auto()
    SAVED = auto()
    FAILED = auto()
    ACCESS_DENIED = auto()
    INVALID = auto()
    CONFLICT = auto()

    @property
    def created(self) -> bool:
        """Указывает, что эта попытка впервые подтвердила сохранение."""
        return self is SubmissionResult.SAVED

    @property
    def completed(self) -> bool:
        """Указывает, что диалог можно завершить."""
        return self in (SubmissionResult.SAVED, SubmissionResult.ALREADY_SAVED)
