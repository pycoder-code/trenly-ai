"""Клиент в админке без анкеты."""

from django.contrib import admin
from django.test import TestCase
from trainers.tests.test_admin import create_trainer

from clients.models import Client


class ClientModelTests(TestCase):
    """Админка знает клиента."""

    def test_client_is_registered(self):
        """Клиент зарегистрирован в админке."""
        self.assertIn(Client, admin.site._registry)

    def test_new_client_has_no_idempotency_key(self):
        """Ключ идемпотентности пуст, пока анкету не сохранили."""
        person = Client.objects.create(trainer=create_trainer(), telegram_user_id=9, first_name='Анна')
        self.assertIsNone(person.idempotency_key)
