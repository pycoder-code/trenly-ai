"""Заполнение каталога стандартными целями."""

from typing import ClassVar

from django.db import migrations

GOAL_NAMES = ('weight_loss', 'gain_muscle', 'definition', 'health', 'functional')


def seed_goal_catalog(apps, schema_editor):
    """Добавляет отсутствующие цели и сохраняет настройки существующих."""
    goal = apps.get_model('goals', 'Goal')
    catalog = goal.objects.using(schema_editor.connection.alias)
    for name in GOAL_NAMES:
        catalog.get_or_create(name=name)


class Migration(migrations.Migration):
    """Заполняет каталог после создания таблицы."""

    dependencies: ClassVar = [('goals', '0001_initial')]
    operations: ClassVar = [migrations.RunPython(seed_goal_catalog, migrations.RunPython.noop)]
