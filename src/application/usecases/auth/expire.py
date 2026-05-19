from sqlalchemy.ext.asyncio import AsyncSession

from src.application.ports.services.user_session import UserSessionServicePort


class ExpireSessionUseCase:
    def __init__(
        self,
        service: UserSessionServicePort,
        session: AsyncSession
    ):
        self.service = service
        self.__session = session

    async def __call__(
        self,
        quantity: int
    ):
        async with self.__session.begin():
            await self.service.delete_expired(quantity)