"""Анкета на подставном HTTP."""

import json
import unittest
from unittest.mock import AsyncMock, Mock

import httpx
from infrastructure.api.client import TrenlyApi
from tgbot.dialogs.onboarding.getters import confirm_getter, goals_getter, trainer_getter, trainer_media
from tgbot.dialogs.onboarding.handlers import (
    cancel_handler,
    edit_handler,
    on_confirm_handler,
    on_dialog_start_handler,
    to_confirm_handler,
)
from tgbot.dialogs.onboarding.texts.confirm import SAVE_ERRORS, SAVED
from tgbot.dialogs.onboarding.texts.invite import ASK_LINK, INVITE_ERROR
from tgbot.handlers.start import on_start_handler
from tgbot.services.onboarding import OnboardingService
from tgbot.services.onboarding.enums import SubmissionResult, SubmissionStatus


def service_with(test, *replies, on_request=None):
    """Создаёт HTTP-клиент с подставными ответами и журналом запросов."""
    calls = []
    responses = iter(replies)

    def respond(request: httpx.Request) -> httpx.Response:
        """Записывает запрос и отдаёт следующий ответ."""
        if on_request is not None:
            on_request()
        payload = json.loads(request.content) if request.content else None
        calls.append((request.method, str(request.url), request.headers, payload))
        reply = next(responses)
        if isinstance(reply, httpx.RequestError):
            raise reply
        status, body = reply
        return httpx.Response(status) if body is None else httpx.Response(status, json=body)

    client = httpx.AsyncClient(
        base_url="http://api.test",
        headers={"Authorization": "Bearer bot-service-secret"},
        transport=httpx.MockTransport(respond),
    )
    test.addAsyncCleanup(client.aclose)
    return OnboardingService(TrenlyApi(client)), calls


class User:
    """Участник тестового диалога."""

    def __init__(self, user_id=10, username="client"):
        """Задаёт идентификатор и имя пользователя."""
        self.id = user_id
        self.username = username


class Message:
    """Сообщение с журналом ответов."""

    def __init__(self, user=None):
        """Создаёт сообщение клиента."""
        self.from_user = user or User()
        self.texts = []

    async def answer(self, text):
        """Записывает ответ бота."""
        self.texts.append(text)


class Command:
    """Аргументы команды запуска."""

    def __init__(self, args):
        """Запоминает код приглашения."""
        self.args = args


class Manager:
    """Контекст анкеты без Telegram."""

    def __init__(self, data=None, service=None):
        """Связывает черновик и клиент API."""
        self.dialog_data = data or {}
        self.middleware_data = {"onboarding_service": service}
        self.started = None
        self.done_called = False

    def has_context(self):
        """Проверяет наличие открытой анкеты."""
        return bool(self.dialog_data)

    async def start(self, state, mode=None, data=None):
        """Запоминает начальные данные анкеты."""
        self.started = data

    async def done(self):
        """Отмечает завершение анкеты."""
        self.done_called = True


class Callback:
    """Нажатие кнопки подтверждения."""

    def __init__(self):
        """Подготавливает сообщение для ответа."""
        self.message = Message()


TRAINER = {"id": 3, "first_name": "Иван", "last_name": "Петров", "photo": "https://photos.example/face.jpg"}
GOALS = [{"id": 1, "name": "Сила"}, {"id": 2, "name": "Выносливость"}, {"id": 3, "name": "Гибкость"}]


def filled(batch="batch-1"):
    """Создаёт заполненную анкету до отправки."""
    return {
        "idempotency_key": batch,
        "telegram_user_id": 10,
        "telegram_username": "client",
        "invite_code": "Ab12Cd",
        "trainer_first_name": "Иван",
        "trainer_last_name": "Петров",
        "photo": None,
        "first_name": "Елена",
        "last_name": "Волкова",
        "height": 170,
        "weight": "60.5",
        "goal_ids": [1],
        "goals": GOALS,
        "submission_status": SubmissionStatus.DRAFT,
    }


class OnboardingTests(unittest.IsolatedAsyncioTestCase):
    """Проверки открытия и сохранения анкеты."""

    def test_error_messages_cover_all_failed_submissions(self):
        """Для каждого отказа сервиса диалог содержит подсказку."""
        self.assertEqual(set(SAVE_ERRORS), {result.value for result in SubmissionResult if not result.completed})

    async def test_start_with_code_shows_name_and_photo_without_create(self):
        """Приглашение загружает карточку без создания клиента."""
        service, calls = service_with(self, (200, TRAINER))
        message = Message()
        manager = Manager()
        await on_start_handler(message, Command("Ab12Cd"), manager, service)

        self.assertEqual(manager.started["trainer_first_name"], "Иван")
        self.assertEqual(manager.started["trainer_last_name"], "Петров")
        self.assertEqual(manager.started["photo"], "https://photos.example/face.jpg")
        self.assertIsNotNone(trainer_media(manager.started["photo"]))
        self.assertIsNone(trainer_media(None))
        self.assertEqual(message.texts, [])
        self.assertEqual([call[0] for call in calls], ["GET"])
        self.assertTrue(calls[0][1].endswith("/api/trainers/invite/Ab12Cd/"))

    async def test_start_without_photo_stays_text(self):
        """Карточка без фотографии остаётся текстовой."""
        card = {**TRAINER, "photo": None}
        service, calls = service_with(self, (200, card))
        manager = Manager()
        await on_start_handler(Message(), Command("Ab12Cd"), manager, service)
        self.assertIsNone(manager.started["photo"])
        self.assertIsNone(trainer_media(None))
        self.assertEqual([call[0] for call in calls], ["GET"])

    async def test_window_reads_trainer_from_start_data(self):
        """Первое окно получает данные приглашения."""
        service, _calls = service_with(self, (200, TRAINER))

        class StartManager(Manager):
            """Имитирует запуск диалога с пустым контекстом."""

            async def start(self, state, mode=None, data=None):
                """Вызывает обработчик открытия окна."""
                await on_dialog_start_handler(data, self)

        manager = StartManager()
        await on_start_handler(Message(), Command("Ab12Cd"), manager, service)
        shown = await trainer_getter(manager)
        self.assertEqual(shown["first_name"], "Иван")
        self.assertEqual(shown["last_name"], "Петров")
        self.assertEqual(manager.dialog_data["invite_code"], "Ab12Cd")

    async def test_missing_unknown_and_blocked_do_not_start(self):
        """Отсутствующий или недействительный код не открывает анкету."""
        for args, reply, text in (
            ("", None, ASK_LINK),
            ("NoSuch", (404, {"detail": "Приглашение не найдено."}), ASK_LINK),
            ("Blockd", (404, {"detail": "Приглашение не найдено."}), ASK_LINK),
        ):
            replies = [] if reply is None else [reply]
            service, calls = service_with(self, *replies)
            message = Message()
            manager = Manager()
            await on_start_handler(message, Command(args), manager, service)
            self.assertIsNone(manager.started)
            self.assertEqual(message.texts, [text])
            self.assertFalse(any(call[0] == "POST" for call in calls))

    async def test_catalog_retry(self):
        """Сбой не кешируется, корректный ответ переиспользуется."""
        for failure in ((503, None), (200, [{"id": 1}]), httpx.ConnectError("Сбой")):
            draft = filled()
            draft["goals"] = None
            service, calls = service_with(self, failure, (200, GOALS))
            manager = Manager(draft, service)
            self.assertTrue((await goals_getter(manager, onboarding_service=service))["retry"])
            self.assertIsNone(draft["goals"])
            self.assertEqual(await service.ensure_goals(draft), GOALS)
            self.assertEqual(await service.ensure_goals(draft), GOALS)
            self.assertEqual(len(calls), 2)

    async def test_empty_catalog_cached(self):
        """Пустой каталог отличается от сбоя."""
        draft = filled()
        draft["goals"] = None
        service, calls = service_with(self, (200, []))
        manager = Manager(draft, service)
        self.assertFalse((await goals_getter(manager, onboarding_service=service))["retry"])
        self.assertEqual(await service.ensure_goals(draft), [])
        self.assertEqual(len(calls), 1)

    async def test_invalid_invite_response(self):
        """Сбой API не выдаётся за недействительную ссылку."""
        for failure in ((200, {}), (401, None), (500, None), httpx.ReadTimeout("Сбой")):
            service, _ = service_with(self, failure)
            message, manager = Message(), Manager()
            await on_start_handler(message, Command("Ab12Cd"), manager, service)
            self.assertIsNone(manager.started)
            self.assertEqual(message.texts, [INVITE_ERROR])

    async def test_empty_catalog_does_not_post(self):
        """Пустой каталог блокирует отправку."""
        draft = filled()
        draft["goals"] = []
        draft["goal_ids"] = []
        service, calls = service_with(self)
        result = await service.submit_draft(draft)
        self.assertIs(result, SubmissionResult.EMPTY_GOALS)
        self.assertEqual(calls, [])

    async def test_incomplete_does_not_post(self):
        """Неполная анкета не отправляется."""
        draft = filled()
        draft["last_name"] = ""
        service, calls = service_with(self)
        result = await service.submit_draft(draft)
        self.assertIs(result, SubmissionResult.INCOMPLETE)
        self.assertEqual(calls, [])

    async def test_confirm_posts_one_batch_and_replay_does_not(self):
        """Повторное подтверждение не дублирует запрос."""
        draft = filled()
        callback = Callback()
        seen = []
        service, calls = service_with(self, (201, None), on_request=lambda: seen.append(list(callback.message.texts)))
        manager = Manager(draft, service)

        await on_confirm_handler(callback, None, manager)
        await on_confirm_handler(callback, None, manager)

        self.assertEqual(seen, [[]])
        self.assertEqual(callback.message.texts, [SAVED])
        self.assertEqual(draft["submission_status"], SubmissionStatus.SAVED)
        self.assertTrue(manager.done_called)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][2]["authorization"], "Bearer bot-service-secret")
        payload = calls[0][3]
        self.assertEqual(payload["idempotency_key"], "batch-1")
        self.assertEqual(payload["goal_ids"], [1])
        self.assertEqual(payload["invite_code"], "Ab12Cd")
        self.assertTrue(calls[0][1].endswith("/api/clients/create/"))

    async def test_confirmation_actions_use_shared_service(self):
        """Окно и обе кнопки проверяют доступность действий через переданный сервис."""
        service, calls = service_with(self)
        for status in SubmissionStatus:
            with self.subTest(status=status):
                data = dict(filled(), submission_status=status, save_error="Ошибка")
                shared = Mock(wraps=service)
                manager = Manager(data, shared)
                manager.back = AsyncMock()
                window = await confirm_getter(manager, onboarding_service=shared)
                await edit_handler(Callback(), None, manager)
                await cancel_handler(Callback(), None, manager)
                editable = status == SubmissionStatus.DRAFT
                self.assertEqual(window["editable"], editable)
                self.assertEqual(manager.back.await_count, int(editable))
                self.assertEqual(manager.done_called, editable)
                self.assertEqual("save_error" in data, not editable)
                self.assertEqual(shared.can_edit.call_count, 3)
        self.assertEqual(calls, [])

    async def test_missing_goals_widget(self):
        """Отсутствие виджета выявляется до изменения анкеты."""
        manager = Manager(filled())
        manager.find = Mock(return_value=None)
        with self.assertRaisesRegex(RuntimeError, "goals"):
            await to_confirm_handler(Callback(), None, manager)

    async def test_saved_without_callback_message(self):
        """Без исходного сообщения подтверждение уходит в ответ на нажатие."""
        service, _ = service_with(self, (201, None))
        manager = Manager(filled(), service)
        callback = Callback()
        callback.message = None
        callback.answer = AsyncMock()
        await on_confirm_handler(callback, None, manager)
        callback.answer.assert_awaited_once_with(SAVED)
        self.assertTrue(manager.done_called)

    async def test_failed_save_is_not_announced_as_saved(self):
        """Конфликт оставляет анкету открытой без сообщения об успехе."""
        draft = filled()
        draft["submission_status"] = SubmissionStatus.PENDING
        service, calls = service_with(self, (409, {"detail": "Не удалось сохранить анкету."}))
        callback = Callback()
        manager = Manager(draft, service)
        await on_confirm_handler(callback, None, manager)
        self.assertEqual(callback.message.texts, [])
        self.assertEqual(draft["submission_status"], SubmissionStatus.DRAFT)
        self.assertEqual(draft["save_error"], SAVE_ERRORS["conflict"])
        self.assertFalse(manager.done_called)
        self.assertEqual(len(calls), 1)

    async def test_network_error_leaves_questionnaire_unsaved(self):
        """Сбой соединения оставляет анкету доступной для повторной отправки."""
        draft = filled()
        service, calls = service_with(self, httpx.ConnectError("Соединение недоступно"), (201, None))
        self.assertIs(await service.submit_draft(draft), SubmissionResult.FAILED)
        self.assertEqual(draft["submission_status"], SubmissionStatus.PENDING)
        self.assertIs(await service.submit_draft(draft), SubmissionResult.SAVED)
        self.assertEqual(len(calls), 2)

        self.assertEqual(calls[0][3], calls[1][3])

    async def test_invalid_submission(self):
        """Ошибка данных разрешает исправление анкеты."""
        draft = filled()
        draft["submission_status"] = SubmissionStatus.PENDING
        service, _ = service_with(self, (400, {}))
        self.assertIs(await service.submit_draft(draft), SubmissionResult.INVALID)
        self.assertEqual(draft["submission_status"], SubmissionStatus.DRAFT)

    async def test_invalid_goal_selection(self):
        """Пустой выбор, повторы, лишние и неизвестные цели не отправляются."""
        service, calls = service_with(self)
        for ids in ([], [1, 1], [1, 2, 3], [99]):
            with self.subTest(ids=ids):
                draft = filled()
                previous = draft["goal_ids"].copy()
                self.assertFalse(service.select_goals(draft, ids))
                self.assertEqual(draft["goal_ids"], previous)
                draft["goal_ids"] = ids
                self.assertIs(await service.submit_draft(draft), SubmissionResult.INCOMPLETE)
        self.assertEqual(calls, [])

    async def test_access_denied_preserves_previous_submission_state(self):
        """Отказ в доступе не меняет известный результат предыдущей попытки."""
        for status in (401, 403):
            for previous in (SubmissionStatus.DRAFT, SubmissionStatus.PENDING):
                with self.subTest(status=status, previous=previous):
                    draft = filled()
                    draft["submission_status"] = previous
                    service, calls = service_with(self, (status, {"detail": "Отказ"}))
                    with self.assertLogs("infrastructure.api.client", level="ERROR") as logs:
                        result = await service.submit_draft(draft)
                    self.assertIs(result, SubmissionResult.ACCESS_DENIED)
                    self.assertEqual(draft["submission_status"], previous)
                    self.assertEqual(len(calls), 1)
                    self.assertIn(str(status), logs.output[0])
                    self.assertNotIn("bot-service-secret", logs.output[0])

    async def test_bad_invite_error_response(self):
        """Ответ 404 без описания не выдаётся за отсутствующее приглашение."""
        for body in (None, {}, {"detail": "  "}, {"detail": 1}):
            service, _ = service_with(self, (404, body))
            message = Message()
            with self.assertLogs("infrastructure.api.client", level="WARNING"):
                await on_start_handler(message, Command("Ab12Cd"), Manager(), service)
            self.assertEqual(message.texts, [INVITE_ERROR])
