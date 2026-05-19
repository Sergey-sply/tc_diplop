from pydantic import BaseModel, EmailStr


class ClientSchema(BaseModel):
    user_id: int


class ClientShortRead(BaseModel):
    id: int
    first_name: str
    last_name: str
    middle_name: str | None = None
    email: EmailStr


class ClientProfileRead(ClientShortRead):
    birth_date: str | None = None
    phone: str | None = None
    height_cm: int | None = None
    weight_kg: float | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None
    medical_notes: str | None = None
