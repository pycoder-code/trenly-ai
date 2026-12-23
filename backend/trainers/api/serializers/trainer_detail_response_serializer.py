"""Ответ с именем и фото текущего тренера."""

from rest_framework import serializers

from trainers.api.serializers.trainer_photo_url_field import TrainerPhotoUrlField


class TrainerDetailResponseSerializer(serializers.Serializer):
    """Имя, фамилия и адрес фото тренера."""

    first_name = serializers.CharField()
    last_name = serializers.CharField()
    photo = TrainerPhotoUrlField(allow_null=True)
    invite_link = serializers.CharField()
