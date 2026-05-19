
from src.application.ports.repositories.role import RoleRepositoryPort
from src.application.ports.services.role import RoleServicePort


class RoleService(RoleServicePort):
    def __init__(self, repo: RoleRepositoryPort):
        self.repo = repo

    async def create(self, name: str) -> None:
        return await self.repo.create(name)

    async def add_role(self, user_id: int, role: str) -> None:
        return await self.repo.add_role(user_id, role)
