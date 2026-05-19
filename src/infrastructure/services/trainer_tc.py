from src.application.ports.repositories.trainer_tc import TrainerRepositoryPort
from src.application.ports.services.trainer_tc import TrainerServicePort
from src.application.schemas.trainer import TrainerCreate, TrainerRead, TrainerUpdate


class TrainerService(TrainerServicePort):
    def __init__(self, repo: TrainerRepositoryPort):
        self.repo = repo

    async def create(self, data: TrainerCreate) -> TrainerRead:
        return await self.repo.create(data)

    async def get(self, trainer_id: int) -> TrainerRead | None:
        return await self.repo.get(trainer_id)

    async def list(self) -> list[TrainerRead]:
        return await self.repo.list()

    async def update(self, trainer_id: int, data: TrainerUpdate) -> None:
        return await self.repo.update(trainer_id, data)
