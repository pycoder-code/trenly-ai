"""Сценарий сохранения анкеты."""

from django.db import IntegrityError, transaction
from goals.repositories import GoalRepository
from trainers.repositories import TrainerRepository

from clients.constants import MAX_GOALS
from clients.dto import ClientCreateDto
from clients.exceptions import ClientCreateError, TrainerUnavailableError
from clients.repositories import ClientRepository


class ClientCreateService:
    """Сохраняет анкету клиента с защитой от повторного создания."""

    def __init__(
        self,
        client_repository: ClientRepository | None = None,
        trainer_repository: TrainerRepository | None = None,
        goal_repository: GoalRepository | None = None,
    ) -> None:
        """Подключает репозитории клиента, тренера и целей."""
        self.client_repository = client_repository or ClientRepository()
        self.trainer_repository = trainer_repository or TrainerRepository()
        self.goal_repository = goal_repository or GoalRepository()

    def run(self, params: ClientCreateDto) -> None:
        """Создаёт клиента или сообщает причину отказа."""
        if self._is_replay(params):
            return
        try:
            with transaction.atomic():
                self._create(params)
        except IntegrityError:
            # После отката видна анкета, которую успел сохранить параллельный запрос.
            if not self._is_replay(params):
                raise

    def _is_replay(self, params: ClientCreateDto) -> bool:
        """Отличает повтор сохранённой анкеты от конфликта регистрации."""
        registration = self.client_repository.find_registration(params.idempotency_key, params.telegram_user_id)
        if registration is None:
            return False
        key, user_id = registration
        if user_id != params.telegram_user_id:
            raise ClientCreateError('Ключ идемпотентности уже используется.')
        if key != params.idempotency_key:
            raise ClientCreateError('Пользователь Telegram уже зарегистрирован.')
        return True

    def _create(self, params: ClientCreateDto) -> None:
        """Проверяет доступность тренера и целей под блокировкой и сохраняет анкету."""
        trainer_entity = self.trainer_repository.get_by_invite_token(params.invite_code, for_update=True)
        if trainer_entity is None:
            raise TrainerUnavailableError('Тренер не найден')

        goals = self.goal_repository.lock_active_by_ids(params.goal_ids)

        if not 1 <= len(goals) <= MAX_GOALS or len(goals) != len(params.goal_ids):
            raise ClientCreateError('Нужна одна или две разные активные цели.')

        self.client_repository.create(
            trainer_id=trainer_entity.id,
            telegram_user_id=params.telegram_user_id,
            telegram_username=params.telegram_username,
            first_name=params.first_name,
            last_name=params.last_name,
            height=params.height,
            weight=params.weight,
            goal_ids=[goal.id for goal in goals],
            idempotency_key=params.idempotency_key,
        )
