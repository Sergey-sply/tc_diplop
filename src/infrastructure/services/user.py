from typing import Protocol

from src.application.ports.repositories.user import UserRepositoryPort
from src.application.ports.services.user import UserServicePort
from src.application.schemas.auth import SignUpRequest
from src.application.schemas.user import UserFullInfoSchema, UserSchema


class UserService(UserServicePort):
    def __init__(self, repo: UserRepositoryPort):
        self.repo = repo

    async def create(self, data: SignUpRequest) -> UserSchema:
        return await self.repo.create(data)

    async def exist_by_email(self, email: str) -> bool:
        return await self.repo.exist_by_email(email)

    async def get_by_email(self, email: str) -> UserSchema | None:
        return await self.repo.get_by_email(email)

    async def get_by_id(self, user_id: int) -> UserSchema | None:
        return await self.repo.get_by_id(user_id)

    async def get_full_info_by_id(self, user_id: int) -> UserFullInfoSchema | None:
        return await self.repo.get_full_info_by_id(user_id)