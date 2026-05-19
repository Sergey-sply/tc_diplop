import jwt
from dishka import FromDishka
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, HTTPBearer, HTTPAuthorizationCredentials
from starlette import status
from starlette.requests import Request

from src.application.core.exceptions.auth import AccessTokenExpired, AccessTokenInvalid
from src.application.ports.services.security.jwt import JWTProcessorPort
from src.application.schemas.user import UserBaseSchema
from src.infrastructure.core.settings import settings

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/signin")
http_bearer_scheme = HTTPBearer()

def parse_token(access_token: str) -> UserBaseSchema:
    try:
        payload = jwt.decode(access_token, settings.jwt_public_key, algorithms=[settings.jwt_algorithm])
        user_id = payload.get("sub")
        if not user_id:
            raise ValueError("Access token missing 'sub' field")

        return UserBaseSchema(
            id=user_id,
            roles=payload.get("roles") or []
        )
    except jwt.ExpiredSignatureError:
        # raise AccessTokenExpired
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token expired"
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token invalid"
        )
        # raise AccessTokenInvalid


def get_token_payload(
    token_auth: HTTPAuthorizationCredentials = Depends(http_bearer_scheme),
) -> UserBaseSchema:
    return parse_token(token_auth.credentials)


async def get_refresh_token(request: Request) -> str:
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token missing"
        )
    return refresh_token