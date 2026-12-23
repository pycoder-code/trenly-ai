"""URL фотографии тренера в ответе API."""

from urllib.parse import urljoin, urlsplit

from django.core.files.storage import storages
from rest_framework import serializers


class TrainerPhotoUrlField(serializers.CharField):
    """Преобразует имя файла в адрес, доступный клиенту API."""

    def to_representation(self, value: str) -> str | None:
        """Возвращает адрес из хранилища или пустое значение."""
        if not value:
            return None
        url = storages['trainer_photos'].url(value)
        if urlsplit(url).scheme:
            return url
        return self.context['request'].build_absolute_uri(urljoin('/', url))
