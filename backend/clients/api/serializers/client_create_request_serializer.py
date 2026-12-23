"""Тело сохранения анкеты."""

from decimal import Decimal

from rest_framework import serializers

from clients.constants import MAX_GOALS


class ClientCreateRequestSerializer(serializers.Serializer):
    """Пачка анкеты, которую бот отправляет одним запросом."""

    telegram_user_id = serializers.IntegerField(min_value=1)
    telegram_username = serializers.CharField(max_length=32, allow_blank=True, required=False, default='')
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150, allow_blank=False)
    height = serializers.IntegerField(min_value=1, max_value=32767)
    weight = serializers.DecimalField(max_digits=5, decimal_places=1, min_value=Decimal('0.1'))
    goal_ids = serializers.ListField(child=serializers.IntegerField(min_value=1), min_length=1, max_length=MAX_GOALS)
    invite_code = serializers.CharField(min_length=6, max_length=6)
    idempotency_key = serializers.CharField(max_length=64)
