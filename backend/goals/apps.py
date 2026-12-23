"""Приложение Django для целей занятий."""

from django.apps import AppConfig


class GoalsConfig(AppConfig):
    """Регистрирует каталог целей."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'goals'
    verbose_name = 'Цели'
