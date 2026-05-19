from pydantic import BaseModel, Field


class ActivityCreate(BaseModel):
    name: str
    description: str | None = None
    duration_minutes: int = Field(gt=0)
    max_group_size: int = Field(gt=0)
    is_assessment: bool = False
    is_active: bool = True


class ActivityRead(ActivityCreate):
    id: int


class NormativeCreate(BaseModel):
    name: str
    unit: str | None = None
    value_type: str = "number"
    description: str | None = None
    better_high: bool = True


class NormativeRead(NormativeCreate):
    id: int


class CourseStepCreate(BaseModel):
    activity_id: int
    title: str | None = None
    notes: str | None = None


class CourseStepRead(BaseModel):
    id: int
    sequence_no: int
    activity_id: int
    activity_name: str
    title: str | None = None
    notes: str | None = None


class CourseCreate(BaseModel):
    name: str
    description: str | None = None
    is_active: bool = True
    steps: list[CourseStepCreate]


class CourseShortRead(BaseModel):
    id: int
    name: str
    description: str | None = None
    session_count: int
    is_active: bool


class CourseRead(CourseShortRead):
    steps: list[CourseStepRead]
