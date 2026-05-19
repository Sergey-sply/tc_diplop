from datetime import date, datetime

from pydantic import BaseModel, Field


class WeeklyScheduleSlotCreate(BaseModel):
    activity_id: int
    trainer_id: int
    starts_at: datetime
    ends_at: datetime
    capacity: int | None = Field(default=None, gt=0)
    status: str = "open"


class DuplicateWeekScheduleRequest(BaseModel):
    source_week_start: date
    target_week_start: date


class DuplicateWeekScheduleResult(BaseModel):
    created_ids: list[int]
    created_count: int
    skipped_count: int


class TrainingSlotRead(BaseModel):
    id: int
    activity_id: int
    activity_name: str
    trainer_id: int
    trainer_name: str
    starts_at: datetime
    ends_at: datetime
    capacity: int
    current_load: int
    status: str


class TrainingSlotAttendeeRead(BaseModel):
    plan_item_id: int
    enrollment_id: int
    client_id: int
    client_name: str
    course_name: str
    attendance_status: str


class TrainerWeekSlotRead(TrainingSlotRead):
    attendees: list[TrainingSlotAttendeeRead]
