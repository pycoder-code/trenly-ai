"""Чтение имени и фото текущего тренера."""

from common.constants import INVALID_CREDENTIALS
from config.authentication.trainer_token_authentication import TrainerTokenAuthentication
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from trainers.api.serializers import TrainerDetailResponseSerializer
from trainers.dto import TrainerDetailDto
from trainers.services import TrainerDetailService


class TrainerDetailView(APIView):
    """Отдаёт имя, фамилию и адрес фото тренера из токена доступа."""

    authentication_classes = (TrainerTokenAuthentication,)
    permission_classes = (IsAuthenticated,)

    @extend_schema(responses=TrainerDetailResponseSerializer)
    def get(self, request):
        """Имя, фамилия и адрес фото или отказ, если тренера уже нет."""
        params = TrainerDetailDto(trainer_id=request.user.pk)
        trainer_entity = TrainerDetailService().run(params)
        if trainer_entity is None:
            return Response({'detail': INVALID_CREDENTIALS}, status=401)
        return Response(TrainerDetailResponseSerializer(trainer_entity, context={'request': request}).data)
