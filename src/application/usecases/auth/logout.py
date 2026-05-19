from sqlalchemy.ext.asyncio import AsyncSession

from src.api.security.user_info import RequestClient
from src.application.ports.services.security.jwt import JWTProcessorPort
from src.application.ports.services.user_session import UserSessionServicePort
from src.application.schemas.auth import SuccessRefreshTokensSchema
from src.application.schemas.user import UserBaseSchema
from src.infrastructure.core.logger import get_logger
from src.infrastructure.core.settings import Settings

log = get_logger(__name__)

class LogoutUseCase:
    def __init__(
        self,
        user_session_service: UserSessionServicePort,
        session: AsyncSession
    ):
        self.user_session_service = user_session_service

        self.__session = session

    async def __call__(self, refresh_token: str) -> None:
        try:
            async with self.__session.begin():
                await self.user_session_service.delete_one(refresh_token)

        except Exception as e:
            log.error("Error in LogoutUseCase", exc_info=True)



class LogoutAllUseCase:
    def __init__(
        self,
        user_session_service: UserSessionServicePort,
        jwt_processor: JWTProcessorPort,
        settings: Settings,
        session: AsyncSession
    ):
        self.user_session_service = user_session_service
        self.jwt_processor = jwt_processor
        self.settings = settings

        self.__session = session

    async def __call__(
        self,
        user: UserBaseSchema,
        client: RequestClient
    ) -> SuccessRefreshTokensSchema:
        # удалить все сеансы по user_id, кроме текущего
        try:
            async with self.__session.begin():
                await self.user_session_service.delete_all(user.id)
                user_session = await self.user_session_service.create(
                    user_id=user.id,
                    expire_time=self.settings.refresh_token_expire,
                    device_id=client.device_id
                )
                access_token = self.jwt_processor.generate_access_token(
                    user_data=UserBaseSchema(
                        id=user.id,
                        roles=user.roles
                    ),
                    expire_time=self.settings.access_token_expire
                )
            return SuccessRefreshTokensSchema(
                refresh_token=user_session.token, access_token=access_token
            )
        except Exception as e:
            log.error("Error on LogoutAllUseCase", exc_info=True)
            raise e

