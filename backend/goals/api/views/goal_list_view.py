"""Каталог целей для бота."""

from config.authentication.bot_service_token_authentication import BotServiceTokenAuthentication
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from goals.api.serializers import GoalResponseSerializer
from goals.services import GoalListService


class GoalListView(APIView):
    """Отдаёт общий каталог целей."""

    authentication_classes = (BotServiceTokenAuthentication,)
    permission_classes = (IsAuthenticated,)

    @extend_schema(responses=GoalResponseSerializer(many=True))
    def get(self, request):
        """Все цели или пустой список."""
        goals = GoalListService().run()
        return Response(GoalResponseSerializer(goals, many=True).data)
