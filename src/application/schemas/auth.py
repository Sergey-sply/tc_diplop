from pydantic import BaseModel, EmailStr

from src.application.schemas.user import UserSchema


class SignUpRequest(BaseModel):
    email: EmailStr
    password: str
    first_name: str
    last_name: str
    middle_name: str | None

class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class SuccessSignUpSchema(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserSchema

class SuccessLoginSchema(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserSchema

class SuccessRefreshTokensSchema(BaseModel):
    access_token: str
    refresh_token: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
