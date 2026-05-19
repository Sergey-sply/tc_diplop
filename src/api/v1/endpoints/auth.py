from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, HTTPException, Depends
from starlette import status
from starlette.requests import Request
from starlette.responses import Response

from src.api.security.auth import get_token_payload, get_refresh_token
from src.api.security.user_info import RequestClient
from src.application.core.exceptions.auth import UserAlreadyExist, InvalidLoginData, RefreshTokenNotExist, \
    RefreshTokenExpired, AccessTokenExpired, AccessTokenInvalid
from src.application.schemas.auth import SignUpRequest, AuthResponse, LoginRequest
from src.application.schemas.user import UserBaseSchema
from src.application.usecases.auth.login import LoginUseCase
from src.application.usecases.auth.logout import LogoutUseCase, LogoutAllUseCase
from src.application.usecases.auth.refresh_tokens import RefreshTokensUseCase
from src.application.usecases.auth.signup import SignUpUseCase
from src.infrastructure.core.logger import get_logger
from src.infrastructure.core.settings import settings

log = get_logger(__name__)

auth_router = APIRouter(
    prefix="/auth",
    tags=["auth"],
    route_class=DishkaRoute,
)


@auth_router.post("/signup", response_model=AuthResponse)
async def registration(
    response: Response,
    user_data: SignUpRequest,
    client: RequestClient,
    signup_uc: FromDishka[SignUpUseCase]
):
    try:
        data = await signup_uc(
            registration_data=user_data,
            client_info=client
        )

        response.set_cookie(value=data.refresh_token, **settings.COOKIE_SETTINGS)
        return AuthResponse(
            access_token=data.access_token,
            token_type=data.token_type
        )
    except UserAlreadyExist as uae:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"User already exist"
        )


@auth_router.post("/signin", response_model=AuthResponse)
async def login_hnd(
    response: Response,
    login_data: LoginRequest,
    client: RequestClient,
    login_uc: FromDishka[LoginUseCase]
):
    try:
        data = await login_uc(
            email=login_data.email,
            password=login_data.password,
            client_info=client
        )
        response.set_cookie(value=data.refresh_token, **settings.COOKIE_SETTINGS)

        return AuthResponse(
            access_token=data.access_token,
            token_type=data.token_type
        )
    except InvalidLoginData as ild:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )


@auth_router.post("/refresh", response_model=AuthResponse)
async def refresh_hnd(
    response: Response,
    request: Request,
    client: RequestClient,
    refresh_token_uc: FromDishka[RefreshTokensUseCase],
    old_refresh_token: str = Depends(get_refresh_token),
    #user: UserBaseSchema = Depends(get_token_payload)
):
    try:
        new_token_pair = await refresh_token_uc(refresh_token=old_refresh_token, client=client)
        response.set_cookie(value=new_token_pair.refresh_token, **settings.COOKIE_SETTINGS)
        return AuthResponse(
            access_token=new_token_pair.access_token
        )
    except (RefreshTokenNotExist, RefreshTokenExpired):
        response.delete_cookie("refresh_token")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token revoked or expired")


@auth_router.post("/logout")
async def logout_hnd(
    response: Response,
    request: Request,
    logout_uc: FromDishka[LogoutUseCase],
    user: UserBaseSchema = Depends(get_token_payload)
):
    refresh_token = request.cookies.get("refresh_token")
    if refresh_token:
        await logout_uc(refresh_token)
    response.delete_cookie("refresh_token")
    return {"result": "success logout"}


@auth_router.post("/logout-all", response_model=AuthResponse)
async def logout_all_hnd(
    response: Response,
    client: RequestClient,
    logout_uc: FromDishka[LogoutAllUseCase],
    user: UserBaseSchema = Depends(get_token_payload)
):
    try:
        new_tokens = await logout_uc(user, client)
        response.set_cookie("refresh_token", new_tokens.refresh_token)
        return AuthResponse(
            access_token=new_tokens.access_token,
        )
    except AccessTokenExpired as ate:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token expired"
        )
    except AccessTokenInvalid as ati:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid access token"
        )

