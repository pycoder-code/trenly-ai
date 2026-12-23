"""Внутренний API бота: ссылка, цели и анкета."""

from decimal import Decimal
from unittest.mock import patch

from django.db import IntegrityError
from django.test import TestCase, override_settings
from goals.models import Goal, GoalNames
from trainers.models import Trainer
from trainers.tests.test_admin import PASSWORD, create_trainer

from clients.models import Client
from clients.repositories import ClientRepository

BOT_TOKEN = 'bot-service-secret'


def questionnaire(**extra):
    """Пачка анкеты с одной целью."""
    body = {
        'telegram_user_id': 100,
        'telegram_username': 'ann',
        'first_name': 'Анна',
        'last_name': 'Волкова',
        'height': 170,
        'weight': '60.5',
        'goal_ids': extra.pop('goal_ids', []),
        'invite_code': extra.pop('invite_code', ''),
        'idempotency_key': extra.pop('idempotency_key', 'batch-1'),
    }
    body.update(extra)
    return body


@override_settings(BOT_SERVICE_TOKEN=BOT_TOKEN)
class BotApiTests(TestCase):
    """Сервисный токен, карточка тренера, каталог и сохранение анкеты."""

    @classmethod
    def setUpTestData(cls):
        """Создаёт тренера и читает цели, добавленные миграцией."""
        cls.trainer = create_trainer(first_name='Иван', last_name='Петров', invite_token='Xy12Za')
        cls.goal = Goal.objects.get(name=GoalNames.WEIGHT_LOSS)
        cls.other_goal = Goal.objects.get(name=GoalNames.GAIN_MUSCLE)
        cls.bot = {'HTTP_AUTHORIZATION': f'Bearer {BOT_TOKEN}'}

    def test_service_token_opens_bot_path_and_not_cabinet(self):
        """Верный токен бота открывает карточку и не открывает кабинет."""
        found = self.client.get(f'/api/trainers/invite/{self.trainer.invite_token}/', **self.bot)
        self.assertEqual(found.status_code, 200)
        cabinet = self.client.get('/api/trainers/me', **self.bot)
        clients = self.client.get('/api/clients', **self.bot)
        self.assertEqual(cabinet.status_code, 401)
        self.assertEqual(clients.status_code, 401)

    def test_wrong_and_trainer_tokens_are_refused(self):
        """Чужой секрет и токен тренера путь бота не открывают."""
        wrong = self.client.get(
            f'/api/trainers/invite/{self.trainer.invite_token}/',
            HTTP_AUTHORIZATION='Bearer other-secret',
        )
        self.assertEqual(wrong.status_code, 401)
        access = self.client.post(
            '/api/access-tokens',
            {'phone': self.trainer.phone, 'password': PASSWORD},
            content_type='application/json',
        ).json()['access_token']
        trainer_call = self.client.get(
            f'/api/trainers/invite/{self.trainer.invite_token}/',
            HTTP_AUTHORIZATION=f'Bearer {access}',
        )
        self.assertEqual(trainer_call.status_code, 401)

    def test_invite_card_with_and_without_photo(self):
        """Карточка отдаёт имя и фото и не создаёт клиента."""
        plain = self.client.get(f'/api/trainers/invite/{self.trainer.invite_token}/', **self.bot)
        self.assertEqual(plain.status_code, 200)
        self.assertEqual(plain.json()['first_name'], 'Иван')
        self.assertEqual(plain.json()['last_name'], 'Петров')
        self.assertIsNone(plain.json()['photo'])
        self.assertEqual(Client.objects.count(), 0)
        with_photo = create_trainer(phone='+79990000011', photo='face.jpg', invite_token='Ab12Cd')
        photo = self.client.get('/api/trainers/invite/Ab12Cd/', **self.bot)
        self.assertEqual(photo.status_code, 200)
        self.assertIn('face.jpg', photo.json()['photo'])
        self.assertEqual(photo.json()['id'], with_photo.pk)

    def test_unknown_and_blocked_invite(self):
        """Неизвестный код и заблокированный тренер не открывают анкету."""
        missing = self.client.get('/api/trainers/invite/ZzZzZz/', **self.bot)
        self.assertEqual(missing.status_code, 404)
        self.assertNotIn('first_name', missing.json())
        self.trainer.status = Trainer.Status.BLOCKED
        self.trainer.save(update_fields=['status'])
        blocked = self.client.get(f'/api/trainers/invite/{self.trainer.invite_token}/', **self.bot)
        self.assertEqual(blocked.status_code, 404)
        self.assertEqual(blocked.json(), missing.json())
        self.assertEqual(Client.objects.count(), 0)

    def test_goal_catalog_only_includes_active_goals(self):
        """Каталог возвращает id и русские названия активных целей."""
        self.assertCountEqual(Goal.objects.filter(active=True).values_list('name', flat=True), GoalNames.values)
        Goal.objects.exclude(pk__in=[self.goal.pk, self.other_goal.pk]).update(active=False)
        response = self.client.get('/api/goals', **self.bot)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            [
                {'id': self.other_goal.pk, 'name': 'Набор мышечной массы'},
                {'id': self.goal.pk, 'name': 'Снижение веса'},
            ],
        )

    def test_goal_catalog_without_active_goals_is_empty(self):
        """Каталог без доступных целей отдаёт пустой список."""
        Goal.objects.update(active=False)
        response = self.client.get('/api/goals', **self.bot)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

    def test_create_client_with_one_or_two_goals(self):
        """Одна и две цели сохраняются, клиент виден тренеру."""
        created = self._post(
            questionnaire(goal_ids=[self.goal.pk], invite_code=self.trainer.invite_token),
            raise_request_exception=False,
        )
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.content, b'')
        access = self.client.post(
            '/api/access-tokens',
            {'phone': self.trainer.phone, 'password': PASSWORD},
            content_type='application/json',
        ).json()['access_token']
        listing = self.client.get('/api/clients', HTTP_AUTHORIZATION=f'Bearer {access}')
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.json()[0]['first_name'], 'Анна')
        self.assertEqual(listing.json()[0]['goals'], [{'id': self.goal.pk, 'name': 'Снижение веса'}])
        both = self._post(
            questionnaire(
                telegram_user_id=101,
                goal_ids=[self.other_goal.pk, self.goal.pk],
                invite_code=self.trainer.invite_token,
                idempotency_key='batch-2',
            ),
        )
        self.assertEqual(both.status_code, 201)
        self.assertEqual(both.content, b'')
        self.assertCountEqual(Client.objects.get(telegram_user_id=101).goals.all(), [self.goal, self.other_goal])

    def test_invalid_questionnaire_returns_400(self):
        """Неполная анкета и неверное количество целей отклоняются сериализатором."""
        third = Goal.objects.get(name=GoalNames.DEFINITION)
        cases = (
            {'goal_ids': [self.goal.pk, self.other_goal.pk, third.pk]},
            {'goal_ids': []},
            {'goal_ids': [self.goal.pk], 'last_name': ''},
        )
        for fields in cases:
            with self.subTest(fields=fields):
                response = self._post(questionnaire(invite_code=self.trainer.invite_token, **fields))
                self.assertEqual(response.status_code, 400)
        self.assertFalse(Client.objects.exists())

    def test_unavailable_goal_returns_409(self):
        """Неизвестная или неактивная цель отклоняет всю анкету."""
        inactive = Goal.objects.get(name=GoalNames.DEFINITION)
        inactive.active = False
        inactive.save(update_fields=['active'])
        missing_id = max(Goal.objects.values_list('pk', flat=True)) + 1
        cases = (
            [missing_id],
            [self.goal.pk, missing_id],
            [inactive.pk],
            [self.goal.pk, inactive.pk],
        )
        for goal_ids in cases:
            with self.subTest(goal_ids=goal_ids):
                response = self._post(
                    questionnaire(
                        goal_ids=goal_ids,
                        invite_code=self.trainer.invite_token,
                        idempotency_key=f'goals-{goal_ids}',
                    ),
                    raise_request_exception=False,
                )
                self.assertEqual(response.status_code, 409)
                self.assertEqual(response.json(), {'detail': 'Не удалось сохранить анкету клиента.'})
        self.assertFalse(Client.objects.exists())

    def test_repeated_goal_is_saved_once(self):
        """Одинаковые идентификаторы обозначают одну выбранную цель."""
        response = self._post(
            questionnaire(goal_ids=[self.goal.pk, self.goal.pk], invite_code=self.trainer.invite_token),
        )
        self.assertEqual(response.status_code, 201)
        self.assertCountEqual(Client.objects.get().goals.all(), [self.goal])

    def test_unavailable_trainer_returns_409(self):
        """Неизвестный код и заблокированный тренер отклоняют сохранение."""
        missing = self._post(questionnaire(goal_ids=[self.goal.pk], invite_code='AAAAAA'))
        self.assertEqual(missing.status_code, 409)
        self.assertEqual(missing.json(), {'detail': 'Не удалось сохранить анкету клиента.'})
        self.trainer.status = Trainer.Status.BLOCKED
        self.trainer.save(update_fields=['status'])
        blocked = self._post(questionnaire(goal_ids=[self.goal.pk], invite_code=self.trainer.invite_token))
        self.assertEqual(blocked.status_code, 409)
        self.assertEqual(blocked.json(), {'detail': 'Не удалось сохранить анкету клиента.'})
        self.assertFalse(Client.objects.exists())

    def test_replay_returns_201_without_creating_another_client(self):
        """Повтор того же ключа для того же Telegram ID подтверждает сохранение."""
        body = questionnaire(goal_ids=[self.goal.pk], invite_code=self.trainer.invite_token)
        saved = self._create_saved_client(body)
        response = self._post(body)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.content, b'')
        self.assertEqual(Client.objects.get().pk, saved.pk)
        self.assertEqual(Client.objects.get().weight, Decimal('60.5'))

    def test_conflicts_with_saved_client_return_409(self):
        """Другой ключ или другой Telegram ID для занятого ключа дают конфликт."""
        body = questionnaire(goal_ids=[self.goal.pk], invite_code=self.trainer.invite_token)
        saved = self._create_saved_client(body)
        cases = (
            {'idempotency_key': 'batch-other'},
            {'telegram_user_id': body['telegram_user_id'] + 1},
        )
        for fields in cases:
            with self.subTest(fields=fields):
                response = self._post({**body, **fields}, raise_request_exception=False)
                self.assertEqual(response.status_code, 409)
                self.assertEqual(response.json(), {'detail': 'Не удалось сохранить анкету клиента.'})
        self.assertEqual(Client.objects.get().pk, saved.pk)

    def test_registration_after_concurrent_insert(self):
        """Если первая проверка пропустила вставку, повтор читается после отката."""
        body = questionnaire(goal_ids=[self.goal.pk], invite_code=self.trainer.invite_token)
        saved = self._create_saved_client(body)
        registration = (saved.idempotency_key, saved.telegram_user_id)
        for changes, expected in (({}, 201), ({'idempotency_key': 'other'}, 409), ({'telegram_user_id': 101}, 409)):
            with (
                self.subTest(changes=changes),
                patch.object(ClientRepository, 'find_registration', side_effect=[None, registration]) as lookup,
            ):
                response = self._post({**body, **changes})
                self.assertEqual(response.status_code, expected)
                self.assertEqual(lookup.call_count, 2)
        self.assertEqual(Client.objects.get().pk, saved.pk)

    def test_unrelated_integrity_error_is_raised(self):
        """Ошибка без совпадающей анкеты не превращается в успешный ответ."""
        body = questionnaire(goal_ids=[self.goal.pk], invite_code=self.trainer.invite_token)
        with patch.object(ClientRepository, 'create', side_effect=IntegrityError), self.assertRaises(IntegrityError):
            self._post(body)

    def _create_saved_client(self, body):
        """Готовит уже сохранённую анкету для проверки повторной отправки."""
        saved = Client.objects.create(
            trainer=self.trainer,
            telegram_user_id=body['telegram_user_id'],
            first_name=body['first_name'],
            last_name=body['last_name'],
            weight=body['weight'],
            idempotency_key=body['idempotency_key'],
        )
        saved.goals.add(self.goal)
        return saved

    def _post(self, body, *, raise_request_exception=True):
        """Отправляет анкету сервисным токеном."""
        client = self.client_class(raise_request_exception=raise_request_exception)
        return client.post('/api/clients/create/', body, content_type='application/json', **self.bot)
