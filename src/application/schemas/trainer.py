from pydantic import BaseModel


class TrainerCreate(BaseModel):
    user_id: int
    bio: str | None = None
    experience_years: int = 0


class TrainerUpdate(BaseModel):
    bio: str | None = None
    experience_years: int | None = None


class TrainerRead(BaseModel):
    id: int
    first_name: str
    last_name: str
    middle_name: str | None = None
    bio: str | None = None
    image: str | None = None
    experience_years: int
    position_name: str | None = None
