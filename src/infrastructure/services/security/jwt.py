from datetime import datetime, timezone, timedelta
from typing import Protocol

import jwt

from src.application.core.exceptions.auth import AccessTokenExpired, AccessTokenInvalid
from src.application.ports.services.security.jwt import JWTProcessorPort
from src.application.schemas.user import UserBaseSchema
from src.infrastructure.core.settings import Settings


class JWTProcessor(JWTProcessorPort):
    def __init__(self, settings: Settings):
        self.settings = settings

    def generate_access_token(self, user_data: UserBaseSchema, expire_time: int) -> str:
        now =  datetime.now(timezone.utc)
        payload = {
            "iat": now,
            "exp": now + timedelta(seconds=expire_time),
            "sub": str(user_data.id),
            "roles": user_data.roles
        }
        encoded_jwt = jwt.encode(payload, key=self.settings.jwt_private_key, algorithm=self.settings.jwt_algorithm)
        return encoded_jwt

    def parse(self, access_token: str) -> UserBaseSchema:
        try:
            payload = jwt.decode(access_token, self.settings.jwt_public_key, algorithms=[self.settings.jwt_algorithm])
            user_id = payload.get("sub")
            if not user_id:
                raise ValueError("Access token missing 'sub' field")

            return UserBaseSchema(
                id=user_id,
                roles=payload.get("roles") or []
            )
        except jwt.ExpiredSignatureError:
            raise AccessTokenExpired
        except jwt.InvalidTokenError:
            raise AccessTokenInvalid