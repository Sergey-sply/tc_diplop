from datetime import date, datetime

from src.application.ports.repositories.schedule_tc import ScheduleRepositoryPort
from src.application.ports.services.schedule_tc import ScheduleServicePort
from src.application.schemas.schedule import (
    DuplicateWeekScheduleResult,
    TrainerWeekSlotRead,
    TrainingSlotRead,
    WeeklyScheduleSlotCreate,
)


class ScheduleService(ScheduleServicePort):
    def __init__(self, repo: ScheduleRepositoryPort):
        self.repo = repo

    async def create_weekly_slot(self, data: WeeklyScheduleSlotCreate) -> TrainingSlotRead:
        return await self.repo.create_weekly_slot(data)

    async def delete_slot(self, slot_id: int) -> None:
        return await self.repo.delete_slot(slot_id)

    async def duplicate_week_schedule(self, source_week_start: date, target_week_start: date) -> DuplicateWeekScheduleResult:
        return await self.repo.duplicate_week_schedule(source_week_start, target_week_start)

    async def list_slots(self, start_at: datetime, end_at: datetime, trainer_id: int | None = None) -> list[TrainingSlotRead]:
        return await self.repo.list_slots(start_at, end_at, trainer_id=trainer_id)

    async def list_trainer_week_slots(self, trainer_id: int, week_start: date) -> list[TrainerWeekSlotRead]:
        return await self.repo.list_trainer_week_slots(trainer_id, week_start)

    async def find_available_slot(self, activity_id: int, earliest_date: date) -> TrainingSlotRead | None:
        return await self.repo.find_available_slot(activity_id, earliest_date)

    async def reserve_slot(self, slot_id: int) -> None:
        return await self.repo.reserve_slot(slot_id)
