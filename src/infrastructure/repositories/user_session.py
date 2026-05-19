from datetime import datetime, timezone, timedelta

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.core.exceptions.auth import RefreshTokenNotExist
from src.application.ports.repositories.user_session import UserSessionRepositoryPort
from src.application.schemas.user_session import UserSessionSchema
from src.infrastructure.database.models import RefreshToken


class UserSessionRepository(UserSessionRepositoryPort):
    def __init__(
        self,
        session: AsyncSession,
    ):
        self.__session = session

    async def create(self, user_id: int, device_id: str, expire_time: int) -> UserSessionSchema:
        expire_at = datetime.now(timezone.utc) + timedelta(seconds=expire_time)
        user_session = RefreshToken(
            user_id=user_id,
            expire_at=expire_at,
            device_id=device_id
        )
        self.__session.add(user_session)
        await self.__session.flush()
        await self.__session.refresh(user_session)
        return UserSessionSchema(
            id=user_session.id,
            user_id=user_id,
            token=str(user_session.token),
            expire_at=user_session.expire_at,
            device_id=user_session.device_id
        )

    async def get_by_rt(self, refresh_token: str) -> UserSessionSchema | None:
        query = select(
            RefreshToken.id,
            RefreshToken.user_id,
            RefreshToken.token,
            RefreshToken.device_id,
            RefreshToken.expire_at
        ).where(RefreshToken.token == refresh_token)

        result = await self.__session.execute(query)
        session_data = result.first()
        if session_data:
            return UserSessionSchema(
                id=session_data.id,
                user_id=session_data.user_id,
                token=str(session_data.token),
                expire_at=session_data.expire_at,
                device_id=session_data.device_id
            )

    async def refresh_session(self, refresh_token: str, expire_time: int, device_id: str) -> UserSessionSchema:
        delete_query = (
            delete(RefreshToken)
            .where(RefreshToken.token == refresh_token)
            .returning(RefreshToken.user_id)
        )
        delete_result = await self.__session.execute(delete_query)
        returning_result = delete_result.first()
        if not returning_result:
            raise RefreshTokenNotExist
        new_session = await self.create(
            user_id=returning_result.user_id,
            expire_time=expire_time,
            device_id=device_id
        )
        return new_session

    async def delete_one(self, refresh_token: str) -> None:
        stmt = delete(RefreshToken).where(RefreshToken.token == refresh_token)
        await self.__session.execute(stmt)

    async def delete_all(self, user_id: int) -> None:
        stmt = delete(RefreshToken).where(RefreshToken.user_id == user_id)
        await self.__session.execute(stmt)

    async def delete_for_device(self, device_id: str, user_id: int):
        stmt = delete(RefreshToken).where(RefreshToken.user_id == user_id, RefreshToken.device_id == device_id)
        await self.__session.execute(stmt)

    async def delete_expired(self, quantity: int) -> None:
        stmt = delete(RefreshToken).where(
            RefreshToken.id.in_(
                select(RefreshToken.id)
                .where(RefreshToken.expire_at < datetime.now(timezone.utc))
                .limit(quantity)
            )
        )
        await self.__session.execute(stmt)