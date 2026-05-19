from fastapi import Depends, HTTPException
from starlette import status

from src.api.security.auth import get_token_payload
from src.application.schemas.user import UserBaseSchema


class RoleRequired:
    def __init__(self, allowed_roles: list[str]):
        self.allowed_roles = allowed_roles

    def __call__(self, user: UserBaseSchema = Depends(get_token_payload)) -> UserBaseSchema:
        user_roles = set(user.roles)
        if not user_roles.intersection(self.allowed_roles):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")
        return user


get_current_client = RoleRequired(["client", "admin"])
get_current_trainer = RoleRequired(["trainer", "admin"])
get_current_admin = RoleRequired(["admin"])
