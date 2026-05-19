from datetime import date

from pydantic import BaseModel


class QuestionnaireUpsert(BaseModel):
    birth_date: date | None = None
    phone: str | None = None
    height_cm: int | None = None
    weight_kg: float | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None
    medical_notes: str | None = None
    additional_data: dict | None = None


class QuestionnaireRead(QuestionnaireUpsert):
    client_id: int
