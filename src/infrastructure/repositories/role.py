from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.ports.repositories.role import RoleRepositoryPort
from src.infrastructure.database.models import Role, UserRole


class RoleRepository(RoleRepositoryPort):
    def __init__(self, session: AsyncSession):
        self.__session = session

    async def create(self, name: str) -> None:
        role = Role(name=name)
        self.__session.add(role)
        await self.__session.flush()
        # todo add check unique constraint

    async def add_role(self, user_id: int, role: str) -> None:
        stmt = insert(UserRole).from_select(
            ["user_id", "role_id"],
            select(
                user_id,
                Role.id
            ).where(Role.name == role)
        )

        try:
            await self.__session.execute(stmt)
            await self.__session.flush()
        except IntegrityError:
            # role does not exist or user_role already exists
            raise
