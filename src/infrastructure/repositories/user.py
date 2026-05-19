from typing import Protocol

from sqlalchemy import select, exists, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.ports.repositories.user import UserRepositoryPort
from src.application.ports.services.security.password import PasswordProcessorPort
from src.application.schemas.auth import SignUpRequest
from src.application.schemas.user import UserFullInfoSchema, UserSchema
from src.infrastructure.database.models import User, Role, UserRole


class UserRepository(UserRepositoryPort):
    def __init__(
        self,
        session: AsyncSession,
        password_processor: PasswordProcessorPort
    ):
        self.password_processor = password_processor
        self.__session = session

    async def create(self, data: SignUpRequest) -> UserSchema:
        password_hash = self.password_processor.hash_password(data.password)
        user = User(
            first_name=data.first_name,
            last_name=data.last_name,
            middle_name=data.middle_name,
            email=data.email,
            password_hash=password_hash,
            is_active=True,
        )
        self.__session.add(user)
        await self.__session.flush()
        await self.__session.refresh(user)
        return UserSchema(
            id=user.id,
            roles=[],
            email=user.email,
            password_hash=user.password_hash
        )

    async def exist_by_email(self, email: str) -> bool:
        query = select(exists().where(User.email == email))
        result = await self.__session.execute(query)
        return result.scalar()

    async def get_by_email(self, email: str) -> UserSchema | None:
        query = (
            select(
                User.id,
                User.email,
                User.password_hash,
                func.array_remove(func.array_agg(Role.name), None).label("roles")
            )
            .outerjoin(UserRole, User.id == UserRole.user_id)
            .outerjoin(Role, Role.id == UserRole.role_id)
            .where(User.email == email)
            .group_by(User.id)
        )
        result = await self.__session.execute(query)
        user = result.first()

        if user:
            return UserSchema(
                id=user.id,
                roles=user.roles,
                email=user.email,
                password_hash=user.password_hash,
            )

    async def get_by_id(self, user_id: int) -> UserSchema | None:
        query = (
            select(
                User.id,
                User.email,
                User.password_hash,
                func.array_remove(func.array_agg(Role.name), None).label("roles")
            )
            .outerjoin(UserRole, User.id == UserRole.user_id)
            .outerjoin(Role, Role.id == UserRole.role_id)
            .where(User.id == user_id)
            .group_by(User.id)
        )
        result = await self.__session.execute(query)
        user = result.first()

        if user:
            return UserSchema(
                id=user_id,
                roles=user.roles,
                email=user.email,
                password_hash=user.password_hash,
            )

    async def get_full_info_by_id(self, user_id: int) -> UserFullInfoSchema | None:
        query = (
            select(
                User.id,
                User.email,
                User.password_hash,
                User.first_name,
                User.last_name,
                User.middle_name,
                func.array_remove(func.array_agg(Role.name), None).label("roles")
            )
            .outerjoin(UserRole, User.id == UserRole.user_id)
            .outerjoin(Role, Role.id == UserRole.role_id)
            .where(User.id == user_id)
            .group_by(User.id)
        )
        result = await self.__session.execute(query)
        user = result.first()

        if user:
            return UserFullInfoSchema(
                id=user_id,
                roles=user.roles,
                email=user.email,
                first_name=user.first_name,
                last_name=user.last_name,
                middle_name=user.middle_name,
                password_hash=user.password_hash,
            )