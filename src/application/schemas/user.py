from pydantic import BaseModel, EmailStr, Field


class UserBaseSchema(BaseModel):
    id: int
    roles: list[str | None] = Field(default_factory=list)

class UserSchema(UserBaseSchema):
    email: EmailStr
    password_hash: str

class UserFullInfoSchema(UserSchema):
    first_name: str
    last_name: str
    middle_name: str | None