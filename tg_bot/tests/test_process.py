"""Процесс бота не открывает Django и доходит до polling."""

import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.base import StorageKey
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.methods import EditMessageText, SendMessage
from aiogram.types import CallbackQuery, Message, Update
from bot import run
from infrastructure.api.client import TrenlyApi
from infrastructure.api.exceptions import ApiUnavailableError
from infrastructure.api.schemas import GoalResponse, TrainerInviteResponse
from tgbot.config import Settings
from tgbot.services.onboarding import OnboardingService


class ProcessTests(unittest.IsolatedAsyncioTestCase):
    """Проверки сборки процесса и запуска диалога."""

    def test_sources_do_not_import_django(self):
        """Проверяет независимость бота от Django."""
        self.assertNotIn("django", sys.modules)
        root = Path(__file__).resolve().parents[1]
        self.assertNotIn("django", (root / "bot.py").read_text().lower())
        for package in ("tgbot", "infrastructure"):
            for path in (root / package).rglob("*.py"):
                self.assertNotIn("django", path.read_text(encoding="utf-8").lower())

    async def test_run_reaches_polling_with_redis_storage(self):
        """Проверяет запуск, обработку приглашения и закрытие HTTP-клиента."""
        settings = Settings(
            bot_token="1:test",
            api_url="http://localhost:8000",
            service_token="dev-bot-service-token",
            redis_url="redis://localhost:6379/0",
        )
        http_client = httpx.AsyncClient(base_url=settings.api_url)
        api = TrenlyApi(http_client)
        started = {}

        async def start_polling(dispatcher, bot):
            """Передаёт диспетчеру события анкеты без подключения к внешним сервисам."""
            self.addAsyncCleanup(dispatcher.storage.close)
            keys = {
                dispatcher.storage.key_builder.build(
                    StorageKey(bot_id=1, chat_id=2, user_id=2, destiny=destiny), "data"
                )
                for destiny in ("aiogd:stack:default", "aiogd:context:1")
            }
            self.assertEqual(len(keys), 2)
            self.assertIs(dispatcher["onboarding_service"], service)
            self.assertNotIn("api", dispatcher.workflow_data)
            self.assertFalse(http_client.is_closed)
            await self.exercise_dialog(dispatcher, bot, api)
            started["bot"] = bot
            started["storage"] = dispatcher.storage

        service = OnboardingService(api)
        with (
            patch("bot.httpx.AsyncClient", return_value=http_client) as factory,
            patch("bot.TrenlyApi", return_value=api) as api_factory,
            patch("bot.OnboardingService", return_value=service) as service_factory,
            patch.object(Dispatcher, "start_polling", start_polling),
        ):
            await run(settings, bot=Bot("1:test"))
        api_factory.assert_called_once_with(http_client)
        service_factory.assert_called_once_with(api)
        headers = factory.call_args.kwargs["headers"]
        self.assertEqual(headers["Authorization"], f"Bearer {settings.service_token}")
        self.assertEqual(headers["Accept"], "application/json")
        self.assertTrue(http_client.is_closed)
        self.assertIsInstance(started["bot"], Bot)
        self.assertIsInstance(started["storage"], RedisStorage)
        self.assertNotIn("django", sys.modules)

    async def exercise_dialog(self, dispatcher, bot, api):
        """Проходит анкету через реальные окна с имитацией Telegram, Redis и API."""
        redis = dispatcher.storage.redis
        store = {}
        user = {"id": 2, "is_bot": False, "first_name": "Анна"}
        chat = {"id": 2, "type": "private"}
        replies = []
        screen = None
        seq = 0

        def save(key, value, **kwargs):
            """Сохраняет сериализованный контекст между событиями."""
            store[key] = value

        def request(bot, method, **kwargs):
            """Запоминает последнее окно с клавиатурой."""
            nonlocal screen
            if isinstance(method, (SendMessage, EditMessageText)):
                message = Message(
                    message_id=getattr(method, "message_id", None) or seq + 100,
                    date=1700000000,
                    chat=chat,
                    from_user={"id": 1, "is_bot": True, "first_name": "Бот"},
                    text=method.text,
                    reply_markup=method.reply_markup,
                )
                if method.reply_markup:
                    screen = message
                else:
                    replies.append(message.text)
                return message
            return True

        async def send(text):
            """Отправляет текст от клиента."""
            nonlocal seq
            seq += 1
            message = Message(message_id=seq, date=1700000000, chat=chat, from_user=user, text=text)
            await dispatcher.feed_update(bot, Update(update_id=seq, message=message))

        def keyboard():
            """Возвращает подписи кнопок по рядам."""
            return [[button.text for button in row] for row in screen.reply_markup.inline_keyboard]

        async def click(label):
            """Нажимает кнопку последнего окна по видимой подписи."""
            nonlocal seq
            seq += 1
            buttons = {b.text: b.callback_data for row in screen.reply_markup.inline_keyboard for b in row}
            self.assertIn(label, buttons)
            query = CallbackQuery(
                id=str(seq), from_user=user, chat_instance="chat", message=screen, data=buttons[label]
            )
            await dispatcher.feed_update(bot, Update(update_id=seq, callback_query=query))

        trainer = TrainerInviteResponse(id=1, first_name="Иван", last_name="Петров")
        goals = [GoalResponse(id=i, name=name) for i, name in enumerate(["Сила", "Баланс", "Гибкость"], 1)]
        with (
            patch.object(redis, "get", AsyncMock(side_effect=store.get)),
            patch.object(redis, "set", AsyncMock(side_effect=save)),
            patch.object(redis, "delete", AsyncMock(side_effect=lambda key: store.pop(key, None))),
            patch.object(api, "invite", AsyncMock(return_value=trainer)) as invite,
            patch.object(api, "goals", AsyncMock(side_effect=[ApiUnavailableError(), goals])) as catalog,
            patch.object(api, "create_client", AsyncMock(side_effect=[ApiUnavailableError(), None])) as create,
            patch.object(bot.session, "make_request", AsyncMock(side_effect=request)),
        ):
            await send("/start abc123")
            invite.assert_awaited_once_with("abc123")
            self.assertIn("Иван Петров", screen.text)
            await click("Отменить")
            create.assert_not_awaited()
            await send("/start abc123")
            await click("Дальше")
            for invalid, hint, value in (
                (" ", "Введите имя или фамилию.", "Анна"),
                (" ", "Введите имя или фамилию.", "Мирова"),
                ("0", "Введите рост в сантиметрах целым числом.", "172"),
                ("60,55", "Введите вес в килограммах, например 75,5.", "60,5"),
            ):
                replies.clear()
                await send(invalid)
                self.assertEqual(replies, [hint])
                await send(value)
            self.assertNotIn(["Дальше"], keyboard())
            await click("Повторить загрузку")
            self.assertEqual(keyboard()[:3], [["Сила"], ["Баланс"], ["Гибкость"]])
            for label in ("Сила", "Баланс", "Гибкость", "Дальше"):
                await click(label)
            self.assertIn("Сила, Баланс", screen.text)
            self.assertNotIn("Гибкость", screen.text)
            self.assertIn("Анна Мирова", screen.text)
            await click("Назад")
            await click("Назад")
            await send("00061,5")
            self.assertEqual(keyboard()[:3], [["✓ Сила"], ["✓ Баланс"], ["Гибкость"]])
            await click("✓ Баланс")
            await click("Дальше")
            self.assertIn("Вес — 61,5 кг", screen.text)
            self.assertNotIn("Баланс", screen.text)
            self.assertEqual(catalog.await_count, 2)
            create.assert_not_awaited()
            await click("Подтвердить")
            self.assertIn("Повторите отправку", screen.text)
            self.assertEqual(keyboard(), [["Повторить отправку"]])
            for command in ("/start", "/start abc123", "/start xyz789"):
                previous_screen = screen
                await send(command)
                self.assertIsNot(screen, previous_screen)
                self.assertEqual(keyboard(), [["Повторить отправку"]])
                self.assertIn("Анна Мирова", screen.text)
            self.assertEqual(create.await_count, 1)
            self.assertEqual(invite.await_count, 2)
            await click("Повторить отправку")
            self.assertEqual(create.await_count, 2)
            self.assertEqual(create.await_args_list[0], create.await_args_list[1])
            self.assertEqual(create.await_args.args[0].weight, "61.5")
            self.assertEqual(create.await_args.args[0].goal_ids, [1])
