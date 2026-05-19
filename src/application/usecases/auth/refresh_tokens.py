from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from src.api.security.user_info import RequestClient
from src.application.core.exceptions.auth import RefreshTokenNotExist, RefreshTokenExpired
from src.application.ports.services.security.jwt import JWTProcessorPort
from src.application.ports.services.user import UserServicePort
from src.application.ports.services.user_session import UserSessionServicePort
from src.application.schemas.auth import SuccessRefreshTokensSchema
from src.infrastructure.core.logger import get_logger
from src.infrastructure.core.settings import Settings

log = get_logger(__name__)

class RefreshTokensUseCase:
    def __init__(
        self,
        user_session_service: UserSessionServicePort,
        user_service: UserServicePort,
        jwt_processor: JWTProcessorPort,
        settings: Settings,
        session: AsyncSession
    ):
        self.user_session_service = user_session_service
        self.user_service = user_service
        self.jwt_processor = jwt_processor
        self.settings = settings

        self.__session = session

    async def __call__(
        self,
        refresh_token: str,
        client: RequestClient
    ) -> SuccessRefreshTokensSchema:
        async with self.__session.begin():
            user_session = await self.user_session_service.get_by_rt(refresh_token)
            if not user_session:
                raise RefreshTokenNotExist
            now = datetime.now(timezone.utc)
            if user_session.expire_at < now:
                raise RefreshTokenExpired

            user = await self.user_service.get_by_id(user_id=user_session.user_id)
            new_session = await self.user_session_service.refresh_session(
                refresh_token=refresh_token,
                expire_time=self.settings.refresh_token_expire,
                device_id=client.device_id
            )
            access_token = self.jwt_processor.generate_access_token(
                user_data=user,
                expire_time=self.settings.access_token_expire
            )
            return SuccessRefreshTokensSchema(
                access_token=access_token,
                refresh_token=new_session.token,
            )