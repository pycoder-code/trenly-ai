"""Параллельные запросы к API на СУБД с блокировкой строк."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from clients.models import Client
from clients.tests.test_bot_api import BOT_TOKEN, questionnaire
from django.db import connections
from django.test import Client as HttpClient
from django.test import TransactionTestCase, override_settings, skipUnlessDBFeature
from goals.models import Goal, GoalNames
from trainers.models import RefreshToken
from trainers.tests.test_admin import PASSWORD, create_trainer


@skipUnlessDBFeature('has_select_for_update_of')
@override_settings(BOT_SERVICE_TOKEN=BOT_TOKEN)
class ConcurrentRequestTests(TransactionTestCase):
    """Два соединения одновременно отправляют запросы с общими данными."""

    def setUp(self):
        """Готовит активного тренера и цель независимо от очистки таблиц."""
        self.trainer = create_trainer()
        goal, _ = Goal.objects.get_or_create(name=GoalNames.WEIGHT_LOSS)
        self.body = questionnaire(goal_ids=[goal.pk], invite_code=self.trainer.invite_token)

    def _post_pair(self, path, first, second, **headers):
        """Синхронизирует старт запросов и закрывает соединения рабочих потоков."""
        barrier = Barrier(2, timeout=10)

        def post(body):
            """Выполняет один запрос в отдельном потоке."""
            try:
                client = HttpClient()
                barrier.wait()
                return client.post(path, body, content_type='application/json', **headers).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            return sorted(pool.map(post, (first, second)))

    def test_refresh_once(self):
        """Только один запрос получает новую пару токенов."""
        response = self.client.post(
            '/api/access-tokens', {'phone': self.trainer.phone, 'password': PASSWORD}, content_type='application/json'
        )
        body = {'refresh_token': response.json()['refresh_token']}
        self.assertEqual(self._post_pair('/api/refresh-tokens', body, body), [201, 401])
        self.assertEqual(RefreshToken.objects.count(), 1)

    def test_same_registration(self):
        """Повтор одной анкеты подтверждается дважды."""
        self.assertEqual(self._register_pair(self.body), [201, 201])

    def test_different_keys(self):
        """Два ключа одного клиента дают один конфликт."""
        self.assertEqual(self._register_pair({**self.body, 'idempotency_key': 'other'}), [201, 409])

    def test_different_users(self):
        """Один ключ двух клиентов даёт один конфликт."""
        self.assertEqual(self._register_pair({**self.body, 'telegram_user_id': 101}), [201, 409])

    def _register_pair(self, second):
        """Проверяет, что после двух отправок в базе осталась одна анкета."""
        codes = self._post_pair('/api/clients/create/', self.body, second, HTTP_AUTHORIZATION=f'Bearer {BOT_TOKEN}')
        self.assertEqual(Client.objects.count(), 1)
        return codes
