from datetime import date, datetime
from typing import Protocol

from src.application.schemas.schedule import (
    DuplicateWeekScheduleResult,
    TrainerWeekSlotRead,
    TrainingSlotRead,
    WeeklyScheduleSlotCreate,
)


class ScheduleRepositoryPort(Protocol):
    async def create_weekly_slot(self, data: WeeklyScheduleSlotCreate) -> TrainingSlotRead: ...
    async def delete_slot(self, slot_id: int) -> None: ...
    async def duplicate_week_schedule(self, source_week_start: date, target_week_start: date) -> DuplicateWeekScheduleResult: ...
    async def list_slots(
        self,
        start_at: datetime,
        end_at: datetime,
        trainer_id: int | None = None,
    ) -> list[TrainingSlotRead]: ...
    async def list_trainer_week_slots(self, trainer_id: int, week_start: date) -> list[TrainerWeekSlotRead]: ...
    async def find_available_slot(self, activity_id: int, earliest_date: date) -> TrainingSlotRead | None: ...
    async def reserve_slot(self, slot_id: int) -> None: ...
