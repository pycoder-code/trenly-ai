"""Ответ с карточкой тренера по ссылке."""

from rest_framework import serializers

from trainers.api.serializers.trainer_photo_url_field import TrainerPhotoUrlField


class TrainerInviteDetailResponseSerializer(serializers.Serializer):
    """Имя, фамилия и адрес фото тренера, которому принадлежит код."""

    id = serializers.IntegerField()
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    photo = TrainerPhotoUrlField(allow_null=True)
