"""Карточка тренера по коду приглашения."""

from config.authentication.bot_service_token_authentication import BotServiceTokenAuthentication
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from trainers.api.serializers import TrainerInviteDetailResponseSerializer
from trainers.constants import MISSING_INVITE
from trainers.dto import TrainerInviteDetailDto
from trainers.services import TrainerInviteDetailService


class TrainerInviteDetailView(APIView):
    """Отдаёт тренера по коду."""

    authentication_classes = (BotServiceTokenAuthentication,)
    permission_classes = (IsAuthenticated,)

    @extend_schema(responses=TrainerInviteDetailResponseSerializer)
    def get(self, request, code: str):
        """Карточка активного тренера или отказ."""
        params = TrainerInviteDetailDto(code=code)
        trainer_entity = TrainerInviteDetailService().run(params)

        if trainer_entity is None:
            return Response({'detail': MISSING_INVITE}, status=404)

        return Response(TrainerInviteDetailResponseSerializer(trainer_entity, context={'request': request}).data)
