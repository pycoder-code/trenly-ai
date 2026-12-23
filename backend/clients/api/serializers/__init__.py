"""Сериализаторы клиента."""

from clients.api.serializers.client_create_request_serializer import ClientCreateRequestSerializer
from clients.api.serializers.client_list_response_serializer import ClientListResponseSerializer

__all__ = [
    'ClientCreateRequestSerializer',
    'ClientListResponseSerializer',
]
