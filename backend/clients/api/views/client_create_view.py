"""Сохранение анкеты ботом."""

from config.authentication.bot_service_token_authentication import BotServiceTokenAuthentication
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from clients.api.serializers import ClientCreateRequestSerializer
from clients.constants import CLIENT_CREATE_CONFLICT
from clients.dto import ClientCreateDto
from clients.exceptions import ClientCreateError, TrainerUnavailableError
from clients.services import ClientCreateService


class ClientCreateView(APIView):
    """Принимает анкету от бота и создаёт клиента."""

    authentication_classes = (BotServiceTokenAuthentication,)
    permission_classes = (IsAuthenticated,)

    @extend_schema(
        operation_id='clients_create',
        request=ClientCreateRequestSerializer,
        responses={
            201: None,
            400: OpenApiResponse(OpenApiTypes.OBJECT, description='Тело запроса не прошло валидацию.'),
            409: OpenApiResponse(
                response={'type': 'object', 'properties': {'detail': {'type': 'string'}}, 'required': ['detail']},
                description=CLIENT_CREATE_CONFLICT,
            ),
        },
    )
    def post(self, request):
        """Создаёт клиента."""
        serializer = ClientCreateRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        params = ClientCreateDto(
            telegram_user_id=data['telegram_user_id'],
            telegram_username=data['telegram_username'],
            first_name=data['first_name'],
            last_name=data['last_name'],
            height=data['height'],
            weight=data['weight'],
            goal_ids=set(data['goal_ids']),
            invite_code=data['invite_code'],
            idempotency_key=data['idempotency_key'],
        )
        try:
            ClientCreateService().run(params)
        except (TrainerUnavailableError, ClientCreateError):
            return Response({'detail': CLIENT_CREATE_CONFLICT}, status=status.HTTP_409_CONFLICT)
        return Response(status=status.HTTP_201_CREATED)
