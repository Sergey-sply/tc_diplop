from sqlalchemy.ext.asyncio import AsyncSession

from src.api.security.user_info import RequestClient
from src.application.core.exceptions.auth import UserAlreadyExist
from src.application.ports.services.client import ClientServicePort
from src.application.ports.services.role import RoleServicePort
from src.application.ports.services.security.jwt import JWTProcessorPort
from src.application.ports.services.user import UserServicePort
from src.application.ports.services.user_session import UserSessionServicePort
from src.application.schemas.auth import SignUpRequest, SuccessSignUpSchema, UserSchema
from src.application.schemas.user import UserBaseSchema
from src.infrastructure.core.logger import get_logger
from src.infrastructure.core.settings import Settings

log = get_logger(__name__)

class SignUpUseCase:
    def __init__(
        self,
        user_service: UserServicePort,
        user_session_service: UserSessionServicePort,
        client_service: ClientServicePort,
        role_service: RoleServicePort,
        jwt_processor: JWTProcessorPort,
        settings: Settings,
        session: AsyncSession
    ):
        self.user_service = user_service
        self.user_session_service = user_session_service
        self.client_service = client_service
        self.role_service = role_service
        self.jwt_processor = jwt_processor
        self.settings = settings

        self.__session = session

    async def __call__(self, registration_data: SignUpRequest, client_info: RequestClient) -> SuccessSignUpSchema:
        try:
            async with self.__session.begin():
                if await self.user_service.exist_by_email(email=registration_data.email):
                    raise UserAlreadyExist(email=registration_data.email)

                user = await self.user_service.create(
                    data=registration_data
                )
                client = await self.client_service.create(
                    user_id=user.id,
                )
                #await self.role_service.add_role(user_id=user.id, role="user")
                await self.role_service.add_role(user_id=user.id, role="client")

                user.roles += ["user", "client"]
                access_token = self.jwt_processor.generate_access_token(
                    UserBaseSchema(
                        id=user.id,
                        roles=user.roles,
                    ),
                    expire_time=self.settings.access_token_expire
                )
                user_session = await self.user_session_service.create(
                    user_id=user.id,
                    expire_time=self.settings.refresh_token_expire,
                    device_id=client_info.device_id
                )
                return SuccessSignUpSchema(
                    access_token=access_token,
                    refresh_token=user_session.token,
                    token_type="bearer",
                    user=UserSchema(
                        id=user.id,
                        email=user.email,
                        roles=user.roles,
                        password_hash=user.password_hash
                    )
                )

        except Exception as e:
            log.error("Error on signup", data=registration_data, exc_info=True)
            # todo log it
            raise e
