"""Каталог фиксированных целей занятий."""

from common.models import TimeStampedModel
from django.db import models


class GoalNames(models.TextChoices):
    """Фиксированные цели занятий."""

    WEIGHT_LOSS = 'weight_loss', 'Снижение веса'
    GAIN_MUSCLE = 'gain_muscle', 'Набор мышечной массы'
    DEFINITION = 'definition', 'Рельеф'
    HEALTH = 'health', 'Укрепление здоровья'
    FUNCTIONAL = 'functional', 'Функциональная подготовка'


class Goal(TimeStampedModel):
    """Одна цель из перечисления."""

    name = models.CharField('название', max_length=32, unique=True, choices=GoalNames.choices)
    active = models.BooleanField('активен', default=True)

    class Meta:
        """Название цели в админке."""

        verbose_name = 'цель'
        verbose_name_plural = 'цели'

    def __str__(self) -> str:
        """Название цели."""
        return self.get_name_display()
