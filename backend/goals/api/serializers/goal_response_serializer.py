"""Ответ каталога целей."""

from rest_framework import serializers


class GoalResponseSerializer(serializers.Serializer):
    """Идентификатор и название цели."""

    id = serializers.IntegerField()
    name = serializers.CharField()
