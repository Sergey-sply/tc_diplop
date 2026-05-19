from sqlalchemy.ext.asyncio import AsyncSession

from src.api.security.user_info import RequestClient
from src.application.core.exceptions.auth import InvalidLoginData
from src.application.ports.services.security.jwt import JWTProcessorPort
from src.application.ports.services.security.password import PasswordProcessorPort
from src.application.ports.services.user import UserServicePort
from src.application.ports.services.user_session import UserSessionServicePort
from src.application.schemas.auth import SuccessLoginSchema
from src.application.schemas.user import UserBaseSchema
from src.infrastructure.core.logger import get_logger
from src.infrastructure.core.settings import Settings

log = get_logger(__name__)

class LoginUseCase:
    def __init__(
        self,
        user_service: UserServicePort,
        user_session_service: UserSessionServicePort,
        jwt_processor: JWTProcessorPort,
        password_processor: PasswordProcessorPort,
        session: AsyncSession,
        settings: Settings
    ):
        self.user_service = user_service
        self.user_session_service = user_session_service
        self.jwt_processor = jwt_processor
        self.password_processor = password_processor
        self.settings = settings

        self.__session = session

    async def __call__(
        self,
        email: str,
        password: str,
        client_info: RequestClient
    ) -> SuccessLoginSchema:
        try:
            async with self.__session.begin():
                user = await self.user_service.get_by_email(email=email)
                if not user or not self.password_processor.verify_password(
                    password=password, hashed_password=user.password_hash
                ):
                    raise InvalidLoginData(f"Incorrect email or password")

                access_token = self.jwt_processor.generate_access_token(
                    user_data=UserBaseSchema(
                        id=user.id,
                        roles=user.roles
                    ),
                    expire_time=self.settings.access_token_expire
                )
                # delete when user signin from the same device
                await self.user_session_service.delete_for_device(
                    device_id=client_info.device_id,
                    user_id=user.id
                )
                user_session = await self.user_session_service.create(
                    user_id=user.id,
                    expire_time=self.settings.refresh_token_expire,
                    device_id=client_info.device_id
                )
            return SuccessLoginSchema(
                access_token=access_token,
                refresh_token=user_session.token,
                token_type="bearer",
                user=user,
            )

        except Exception as e:
            log.error("Error in login", email=email, exc_info=True)
            raise e

