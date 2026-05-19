from typing import Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.ports.repositories.client import ClientRepositoryPort
from src.application.schemas.client import ClientSchema
from src.infrastructure.database.models import Client


class ClientRepository(ClientRepositoryPort):
    def __init__(
        self,
        session: AsyncSession
    ):
        self.__session = session

    async def lock_client(self, client_id: int) -> None:
        stmt = select(Client.id).where(Client.id == client_id).with_for_update()
        await self.__session.execute(stmt)

    async def create(self, user_id: int) -> ClientSchema:
        client = Client(id=user_id)
        self.__session.add(client)
        await self.__session.flush()
        await self.__session.refresh(client)
        return ClientSchema(
            user_id=client.id
        )