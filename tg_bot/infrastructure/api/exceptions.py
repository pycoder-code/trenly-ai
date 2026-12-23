"""Ошибки внутреннего API."""


class TrenlyApiError(Exception):
    """Запрос не завершился ожидаемым ответом."""


class ApiUnavailableError(TrenlyApiError):
    """Сбой соединения или неожиданный статус."""


class InvalidApiResponseError(TrenlyApiError):
    """Содержимое ответа не соответствует контракту."""


class InviteNotFoundError(TrenlyApiError):
    """Приглашение не найдено или тренер недоступен."""


class ClientConflictError(TrenlyApiError):
    """Сохранение конфликтует с текущими данными."""


class InvalidQuestionnaireError(TrenlyApiError):
    """Сервер отклонил поля анкеты."""


class ApiAuthenticationError(TrenlyApiError):
    """Сервер отказал боту в доступе."""
