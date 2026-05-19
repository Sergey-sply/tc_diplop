from typing import Protocol

from src.application.schemas.user import UserBaseSchema


class JWTProcessorPort(Protocol):
    def generate_access_token(self, user_data: UserBaseSchema, expire_time: int) -> str: ...

    def parse(self, access_token: str) -> UserBaseSchema: ...