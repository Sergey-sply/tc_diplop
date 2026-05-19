from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.application.ports.repositories.client import ClientRepositoryPort
from src.application.ports.services.client import ClientServicePort
from src.application.schemas.client import ClientSchema


class ClientService(ClientServicePort):
    def __init__(
        self,
        repo: ClientRepositoryPort
    ):
        self.repo = repo

    async def lock_client(self, client_id: int) -> None:
        return await self.repo.lock_client(client_id=client_id)

    async def create(self, user_id: int) -> ClientSchema:
        return await self.repo.create(user_id)