"""Подключение клиента через внутренний API."""

import secrets
from collections.abc import Mapping
from typing import cast

from infrastructure.api.client import TrenlyApi
from infrastructure.api.exceptions import (
    ApiAuthenticationError,
    ClientConflictError,
    InvalidQuestionnaireError,
    InviteNotFoundError,
    TrenlyApiError,
)
from infrastructure.api.schemas import ClientCreateRequest, TrainerInviteResponse

from .constants import MAX_GOALS
from .enums import SubmissionResult, SubmissionStatus
from .schemas import Goal, OnboardingDraft
from .validators import goals_validator


class OnboardingUnavailableError(Exception):
    """Не удалось загрузить приглашение или каталог целей."""


class OnboardingService:
    """Подключает клиента по приглашению тренера."""

    max_goals = MAX_GOALS

    def __init__(self, api: TrenlyApi) -> None:
        """Принимает общий клиент внутреннего API."""
        self._api = api

    @staticmethod
    def can_edit(data: Mapping[str, object]) -> bool:
        """Разрешает изменение и отмену до отправки."""
        return data.get("submission_status") == SubmissionStatus.DRAFT

    @staticmethod
    def needs_retry(data: Mapping[str, object]) -> bool:
        """Сохраняет возможность повторить отправку с прежним ключом."""
        return data.get("submission_status") == SubmissionStatus.PENDING

    async def open_invite(self, code: str, telegram_user_id: int, telegram_username: str) -> dict[str, object] | None:
        """Создаёт черновик только по действующему приглашению."""
        if not code:
            return None
        try:
            trainer = await self._api.invite(code)
        except InviteNotFoundError:
            return None
        except TrenlyApiError as exc:
            raise OnboardingUnavailableError from exc
        return dict(self._create_draft(trainer, code, telegram_user_id, telegram_username))

    async def ensure_goals(self, data: dict[str, object]) -> list[Goal]:
        """Кеширует только успешно полученный каталог, включая пустой."""
        draft = cast(OnboardingDraft, data)
        if draft["goals"] is None:
            try:
                goals = await self._api.goals()
            except TrenlyApiError as exc:
                raise OnboardingUnavailableError from exc
            draft["goals"] = [Goal(id=item.id, name=item.name) for item in goals]
        return draft["goals"]

    def select_goals(self, data: dict[str, object], goal_ids: list[int]) -> bool:
        """Сохраняет выбор в черновике, если все цели доступны."""
        draft = cast(OnboardingDraft, data)
        if not goals_validator(goal_ids, draft["goals"] or []):
            return False
        draft["goal_ids"] = goal_ids.copy()
        return True

    async def submit_draft(self, data: dict[str, object]) -> SubmissionResult:
        """Повторяет отправку с исходным ключом до подтверждения сервера."""
        draft = cast(OnboardingDraft, data)
        if draft["submission_status"] == SubmissionStatus.SAVED:
            return SubmissionResult.ALREADY_SAVED
        if not draft["goals"]:
            return SubmissionResult.EMPTY_GOALS
        payload = self._build_create_request(draft)
        if payload is None:
            return SubmissionResult.INCOMPLETE

        try:
            await self._api.create_client(payload)
        except InvalidQuestionnaireError:
            draft["submission_status"] = SubmissionStatus.DRAFT
            return SubmissionResult.INVALID
        except ClientConflictError:
            draft["submission_status"] = SubmissionStatus.DRAFT
            return SubmissionResult.CONFLICT
        except ApiAuthenticationError:
            # Отказ в доступе не проясняет результат предыдущей отправки.
            return SubmissionResult.ACCESS_DENIED
        except TrenlyApiError:
            draft["submission_status"] = SubmissionStatus.PENDING
            return SubmissionResult.FAILED
        draft["submission_status"] = SubmissionStatus.SAVED
        return SubmissionResult.SAVED

    @staticmethod
    def _create_draft(
        trainer: TrainerInviteResponse, code: str, telegram_user_id: int, telegram_username: str
    ) -> OnboardingDraft:
        """Создаёт черновик с ключом для всех попыток отправки."""
        return OnboardingDraft(
            idempotency_key=secrets.token_urlsafe(24),
            telegram_user_id=telegram_user_id,
            telegram_username=telegram_username,
            invite_code=code,
            trainer_first_name=trainer.first_name,
            trainer_last_name=trainer.last_name,
            photo=str(trainer.photo) if trainer.photo else None,
            first_name="",
            last_name="",
            height=None,
            weight=None,
            goal_ids=[],
            goals=None,
            submission_status=SubmissionStatus.DRAFT,
        )

    @staticmethod
    def _build_create_request(draft: OnboardingDraft) -> ClientCreateRequest | None:
        """Формирует запрос, если заполнены поля и выбраны доступные цели."""
        height, weight = draft["height"], draft["weight"]
        if not draft["first_name"] or not draft["last_name"] or not height or not weight:
            return None
        if not goals_validator(draft["goal_ids"], draft["goals"] or []):
            return None
        return ClientCreateRequest(
            telegram_user_id=draft["telegram_user_id"],
            telegram_username=draft["telegram_username"],
            first_name=draft["first_name"],
            last_name=draft["last_name"],
            height=height,
            weight=weight,
            goal_ids=draft["goal_ids"],
            invite_code=draft["invite_code"],
            idempotency_key=draft["idempotency_key"],
        )
