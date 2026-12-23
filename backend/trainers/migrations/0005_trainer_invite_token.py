"""Код приглашения у существующих тренеров."""

import secrets
import string

from django.db import migrations, models


def _new_invite_token() -> str:
    """Генерирует код в формате, который вводит эта миграция."""
    return ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(6))


def fill_invite_tokens(apps, schema_editor):
    """Назначает код тренерам, созданным до этого поля."""
    trainer = apps.get_model('trainers', 'Trainer')
    used = set()
    for row in trainer.objects.all():
        code = _new_invite_token()
        while code in used:
            code = _new_invite_token()
        used.add(code)
        row.invite_token = code
        row.save(update_fields=['invite_token'])


class Migration(migrations.Migration):

    dependencies = [
        ('trainers', '0004_trainer_photo_file'),
    ]

    operations = [
        migrations.AddField(
            model_name='trainer',
            name='invite_token',
            field=models.CharField(max_length=6, null=True, verbose_name='код приглашения'),
        ),
        migrations.RunPython(fill_invite_tokens, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='trainer',
            name='invite_token',
            field=models.CharField(max_length=6, unique=True, verbose_name='код приглашения'),
        ),
    ]
