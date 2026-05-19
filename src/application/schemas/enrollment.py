from datetime import date, datetime

from pydantic import BaseModel, Field


class EnrollCourseRequest(BaseModel):
    course_id: int
    start_date: date | None = None


class EnrollmentRead(BaseModel):
    id: int
    client_id: int
    course_id: int
    course_name: str
    start_date: date
    end_date: date | None = None
    status: str


class PlanItemRead(BaseModel):
    id: int
    enrollment_id: int
    sequence_no: int
    activity_id: int
    activity_name: str
    step_title: str | None = None
    planned_starts_at: datetime
    planned_ends_at: datetime
    attendance_status: str
    trainer_id: int
    trainer_name: str
    slot_id: int


class AttendanceMarkRequest(BaseModel):
    attendance_status: str
    notes: str | None = None


class NormativeValueInput(BaseModel):
    normative_id: int
    numeric_value: float | None = None
    text_value: str | None = None
    passed: bool | None = None


class RecordNormativeResultsRequest(BaseModel):
    client_id: int
    notes: str | None = None
    results: list[NormativeValueInput]


class NormativeHistoryPoint(BaseModel):
    plan_item_id: int | None = None
    course_id: int
    course_name: str
    recorded_at: datetime
    normative_id: int
    normative_name: str
    unit: str | None = None
    numeric_value: float | None = None
    text_value: str | None = None
    passed: bool | None = None
