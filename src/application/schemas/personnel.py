from datetime import date, datetime

from pydantic import BaseModel


class PositionCreate(BaseModel):
    name: str
    description: str | None = None
    is_active: bool = True


class PositionUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    is_active: bool | None = None


class PositionRead(BaseModel):
    id: int
    name: str
    description: str | None = None
    is_active: bool


class EmployeeCreate(BaseModel):
    user_id: int
    position_id: int
    personnel_no: str | None = None
    hired_at: date | None = None
    fired_at: date | None = None
    is_active: bool = True


class EmployeeUpdate(BaseModel):
    position_id: int | None = None
    personnel_no: str | None = None
    hired_at: date | None = None
    fired_at: date | None = None
    is_active: bool | None = None


class EmployeeRead(BaseModel):
    id: int
    first_name: str
    last_name: str
    middle_name: str | None = None
    email: str
    position_id: int
    position_name: str
    personnel_no: str | None = None
    hired_at: date | None = None
    fired_at: date | None = None
    is_active: bool
    created: datetime
    updated: datetime
    is_trainer: bool = False
