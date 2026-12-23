"""HTTP-клиент внутреннего API."""

import logging
from typing import TypeVar
from urllib.parse import quote

import httpx
from pydantic import TypeAdapter, ValidationError

from infrastructure.api.exceptions import (
    ApiAuthenticationError,
    ApiUnavailableError,
    ClientConflictError,
    InvalidApiResponseError,
    InvalidQuestionnaireError,
    InviteNotFoundError,
)
from infrastructure.api.schemas import ClientCreateRequest, ErrorResponse, GoalResponse, TrainerInviteResponse

logger = logging.getLogger(__name__)

_ResponseT = TypeVar("_ResponseT")

ERROR_ADAPTER = TypeAdapter(ErrorResponse)
TRAINER_ADAPTER = TypeAdapter(TrainerInviteResponse)
GOALS_ADAPTER = TypeAdapter(list[GoalResponse])


class TrenlyApi:
    """Карточка приглашения, каталог целей и сохранение анкеты."""

    def __init__(self, client: httpx.AsyncClient):
        """Принимает HTTP-клиент с настроенной авторизацией."""
        self._client = client

    async def invite(self, code: str) -> TrainerInviteResponse:
        """Получает карточку тренера по приглашению."""
        response = await self._send("GET", f"/api/trainers/invite/{quote(code, safe='')}/")
        if response.status_code == 404:
            self._parse_response(response, ERROR_ADAPTER, expected_status=404)
            raise InviteNotFoundError
        return self._parse_response(response, TRAINER_ADAPTER)

    async def goals(self) -> list[GoalResponse]:
        """Проверяет каталог целиком до кеширования."""
        return self._parse_response(await self._send("GET", "/api/goals"), GOALS_ADAPTER)

    async def create_client(self, payload: ClientCreateRequest) -> None:
        """Сохраняет анкету или сообщает причину отказа."""
        response = await self._send("POST", "/api/clients/create/", payload.model_dump())
        match response.status_code:
            case 201:
                return
            case 400:
                raise InvalidQuestionnaireError
            case 409:
                raise ClientConflictError
            case status:
                raise ApiUnavailableError(status)

    @staticmethod
    def _parse_response(
        response: httpx.Response, adapter: TypeAdapter[_ResponseT], *, expected_status: int = 200
    ) -> _ResponseT:
        """Проверяет статус и разбирает ответ по указанной схеме."""
        if response.status_code != expected_status:
            raise ApiUnavailableError(response.status_code)
        try:
            return adapter.validate_json(response.content, strict=True)
        except ValidationError as exc:
            logger.warning("Неверный формат ответа API, статус %d, ошибок %d", response.status_code, exc.error_count())
            raise InvalidApiResponseError from exc

    async def _send(self, method: str, path: str, payload: dict | None = None) -> httpx.Response:
        """Обрабатывает сетевые ошибки и отказ в доступе для всех запросов."""
        try:
            response = await self._client.request(method, path, json=payload)
        except httpx.RequestError as exc:
            logger.warning("Сбой запроса %s к API (%s)", method, type(exc).__name__)
            raise ApiUnavailableError from exc
        if response.status_code in (401, 403):
            logger.error("API отклонил сервисный запрос %s, статус %d", method, response.status_code)
            raise ApiAuthenticationError(response.status_code)
        return response
