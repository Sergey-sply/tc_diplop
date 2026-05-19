from src.application.ports.repositories.personnel import EmployeeRepositoryPort, PositionRepositoryPort
from src.application.ports.services.personnel import EmployeeServicePort, PositionServicePort
from src.application.schemas.personnel import EmployeeCreate, EmployeeRead, EmployeeUpdate, PositionCreate, PositionRead, PositionUpdate


class PositionService(PositionServicePort):
    def __init__(self, repo: PositionRepositoryPort):
        self.repo = repo

    async def create(self, data: PositionCreate) -> PositionRead:
        return await self.repo.create(data)

    async def list(self) -> list[PositionRead]:
        return await self.repo.list()

    async def get_by_name(self, name: str) -> PositionRead | None:
        return await self.repo.get_by_name(name)

    async def update(self, position_id: int, data: PositionUpdate) -> PositionRead | None:
        return await self.repo.update(position_id, data)


class EmployeeService(EmployeeServicePort):
    def __init__(self, repo: EmployeeRepositoryPort):
        self.repo = repo

    async def create(self, data: EmployeeCreate) -> EmployeeRead:
        return await self.repo.create(data)

    async def get(self, user_id: int) -> EmployeeRead | None:
        return await self.repo.get(user_id)

    async def list(self) -> list[EmployeeRead]:
        return await self.repo.list()

    async def update(self, user_id: int, data: EmployeeUpdate) -> EmployeeRead | None:
        return await self.repo.update(user_id, data)

    async def ensure_for_position(self, user_id: int, position_name: str) -> EmployeeRead:
        return await self.repo.ensure_for_position(user_id, position_name)
