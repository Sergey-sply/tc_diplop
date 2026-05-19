from typing import Protocol

from src.application.schemas.client import ClientSchema


class ClientRepositoryPort(Protocol):
    async def lock_client(self, client_id: int) -> None: ...
    async def create(self, user_id: int) -> ClientSchema: ...