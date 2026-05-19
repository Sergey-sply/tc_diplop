from src.application.ports.repositories.user_session import UserSessionRepositoryPort
from src.application.ports.services.user_session import UserSessionServicePort
from src.application.schemas.user_session import UserSessionSchema


class UserSessionService(UserSessionServicePort):
    def __init__(self, repo: UserSessionRepositoryPort):
        self.repo = repo

    async def create(self, user_id: int, device_id: str, expire_time: int) -> UserSessionSchema:
        return await self.repo.create(user_id=user_id, expire_time=expire_time, device_id=device_id)

    async def get_by_rt(self, refresh_token: str) -> UserSessionSchema | None:
        return await self.repo.get_by_rt(refresh_token)

    async def refresh_session(self, refresh_token: str, expire_time: int, device_id: str) -> UserSessionSchema:
        return await self.repo.refresh_session(refresh_token, expire_time, device_id)

    async def delete_one(self, refresh_token: str) -> None:
        return await self.repo.delete_one(refresh_token)

    async def delete_all(self, user_id: int) -> None:
        return await self.repo.delete_all(user_id)

    async def delete_for_device(self, device_id: str, user_id: int):
        return await self.repo.delete_for_device(device_id, user_id)

    async def delete_expired(self, quantity: int) -> None:
        return await self.repo.delete_expired(quantity)