"""Проверки контракта карточки тренера и диагностики HTTP-клиента."""

import unittest

import httpx
from infrastructure.api.client import TrenlyApi
from infrastructure.api.exceptions import InvalidApiResponseError
from pydantic import ValidationError


class InviteResponseTests(unittest.IsolatedAsyncioTestCase):
    """Ошибочные ответы не должны раскрывать содержимое карточки в журнале."""

    async def test_invalid_invite_responses(self):
        """Проверяет HTML вместо JSON, пустые поля, длину имён и цепочку исключений."""
        responses = [httpx.Response(404, html="<html>Ошибка прокси</html>")]
        for field in ("first_name", "last_name"):
            for value in ("", "  ", "Я" * 151):
                card = {"id": 1, "first_name": "Иван", "last_name": "Петров", field: value}
                responses.append(httpx.Response(200, json=card))
        for response in responses:
            with self.subTest(body=response.content):
                transport = httpx.MockTransport(lambda request, reply=response: reply)
                async with httpx.AsyncClient(base_url="http://api.test", transport=transport) as client:
                    with (
                        self.assertLogs("infrastructure.api.client", level="WARNING") as logs,
                        self.assertRaises(InvalidApiResponseError) as error,
                    ):
                        await TrenlyApi(client).invite("Ab12Cd")
                    self.assertIsInstance(error.exception.__cause__, ValidationError)
                    for private in ("Иван", "Петров", "Ab12Cd", "Ошибка прокси", "Я"):
                        self.assertNotIn(private, logs.output[0])
