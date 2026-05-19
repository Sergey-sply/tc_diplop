from collections import defaultdict
from datetime import date, datetime, time, timedelta

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.application.core.exceptions.training_center import (
    ForbiddenTrainerAccess,
    PlanningFailed,
    SlotNotFound,
    SlotTemplateOverlap,
)
from src.application.ports.repositories.schedule_tc import ScheduleRepositoryPort
from src.application.schemas.schedule import (
    DuplicateWeekScheduleResult,
    TrainerWeekSlotRead,
    TrainingSlotAttendeeRead,
    TrainingSlotRead,
    WeeklyScheduleSlotCreate,
)
from src.infrastructure.database.models import (
    Client,
    Course,
    CourseEnrollment,
    EnrollmentPlanItem,
    Trainer,
    TrainingActivity,
    TrainingSlot,
    User,
)


class ScheduleRepository(ScheduleRepositoryPort):
    def __init__(self, session: AsyncSession):
        self._session = session

    @staticmethod
    def _times_overlap(start_a: datetime, end_a: datetime, start_b: datetime, end_b: datetime) -> bool:
        return start_a < end_b and end_a > start_b

    async def _build_slot_read_rows(self, stmt) -> list[TrainingSlotRead]:
        result = await self._session.execute(stmt)
        rows: list[TrainingSlotRead] = []
        for slot, activity_name, first_name, last_name in result.all():
            rows.append(
                TrainingSlotRead(
                    id=slot.id,
                    activity_id=slot.activity_id,
                    activity_name=activity_name,
                    trainer_id=slot.trainer_id,
                    trainer_name=f"{last_name} {first_name}",
                    starts_at=slot.starts_at,
                    ends_at=slot.ends_at,
                    capacity=slot.capacity,
                    current_load=slot.current_load,
                    status=slot.status,
                )
            )
        return rows

    async def _check_trainer_overlap(self, trainer_id: int, starts_at: datetime, ends_at: datetime, exclude_slot_id: int | None = None) -> None:
        stmt = select(TrainingSlot).where(TrainingSlot.trainer_id == trainer_id)
        if exclude_slot_id is not None:
            stmt = stmt.where(TrainingSlot.id != exclude_slot_id)
        existing_slots = (await self._session.execute(stmt)).scalars().all()
        for existing in existing_slots:
            if self._times_overlap(existing.starts_at, existing.ends_at, starts_at, ends_at):
                raise SlotTemplateOverlap

    async def create_weekly_slot(self, data: WeeklyScheduleSlotCreate) -> TrainingSlotRead:
        activity = await self._session.get(TrainingActivity, data.activity_id)
        if activity is None:
            raise PlanningFailed("activity not found")
        trainer = await self._session.get(Trainer, data.trainer_id)
        if trainer is None:
            raise PlanningFailed("trainer not found")
        if data.ends_at <= data.starts_at:
            raise PlanningFailed("end time must be later than start time")

        await self._check_trainer_overlap(data.trainer_id, data.starts_at, data.ends_at)

        slot = TrainingSlot(
            slot_template_id=None,
            activity_id=data.activity_id,
            trainer_id=data.trainer_id,
            starts_at=data.starts_at,
            ends_at=data.ends_at,
            capacity=data.capacity or activity.max_group_size,
            current_load=0,
            status=data.status,
        )
        self._session.add(slot)
        await self._session.flush()

        trainer_user = await self._session.get(User, trainer.id)
        return TrainingSlotRead(
            id=slot.id,
            activity_id=slot.activity_id,
            activity_name=activity.name,
            trainer_id=slot.trainer_id,
            trainer_name=f"{trainer_user.last_name} {trainer_user.first_name}",
            starts_at=slot.starts_at,
            ends_at=slot.ends_at,
            capacity=slot.capacity,
            current_load=slot.current_load,
            status=slot.status,
        )

    async def delete_slot(self, slot_id: int) -> None:
        slot = await self._session.get(TrainingSlot, slot_id)
        if slot is None:
            raise SlotNotFound
        if slot.current_load > 0:
            raise PlanningFailed("slot already has assigned clients")
        await self._session.delete(slot)
        await self._session.flush()

    async def duplicate_week_schedule(self, source_week_start: date, target_week_start: date) -> DuplicateWeekScheduleResult:
        source_start = datetime.combine(source_week_start, time.min)
        source_end = source_start + timedelta(days=7)
        delta = datetime.combine(target_week_start, time.min) - source_start

        stmt = select(TrainingSlot).where(TrainingSlot.starts_at >= source_start, TrainingSlot.starts_at < source_end).order_by(TrainingSlot.starts_at)
        source_slots = (await self._session.execute(stmt)).scalars().all()

        created_ids: list[int] = []
        skipped_count = 0
        for source in source_slots:
            new_start = source.starts_at + delta
            new_end = source.ends_at + delta
            try:
                await self._check_trainer_overlap(source.trainer_id, new_start, new_end)
            except SlotTemplateOverlap:
                skipped_count += 1
                continue

            clone = TrainingSlot(
                slot_template_id=None,
                activity_id=source.activity_id,
                trainer_id=source.trainer_id,
                starts_at=new_start,
                ends_at=new_end,
                capacity=source.capacity,
                current_load=0,
                status=source.status,
            )
            self._session.add(clone)
            await self._session.flush()
            created_ids.append(clone.id)

        return DuplicateWeekScheduleResult(
            created_ids=created_ids,
            created_count=len(created_ids),
            skipped_count=skipped_count,
        )

    async def list_slots(self, start_at: datetime, end_at: datetime, trainer_id: int | None = None) -> list[TrainingSlotRead]:
        stmt = (
            select(TrainingSlot, TrainingActivity.name, User.first_name, User.last_name)
            .join(TrainingActivity, TrainingSlot.activity_id == TrainingActivity.id)
            .join(Trainer, TrainingSlot.trainer_id == Trainer.id)
            .join(User, Trainer.id == User.id)
            .where(TrainingSlot.starts_at >= start_at, TrainingSlot.starts_at < end_at)
            .order_by(TrainingSlot.starts_at)
        )
        if trainer_id is not None:
            stmt = stmt.where(TrainingSlot.trainer_id == trainer_id)
        return await self._build_slot_read_rows(stmt)

    async def list_trainer_week_slots(self, trainer_id: int, week_start: date) -> list[TrainerWeekSlotRead]:
        week_start_dt = datetime.combine(week_start, time.min)
        week_end_dt = week_start_dt + timedelta(days=7)

        slot_stmt = (
            select(TrainingSlot, TrainingActivity.name, User.first_name, User.last_name)
            .join(TrainingActivity, TrainingSlot.activity_id == TrainingActivity.id)
            .join(Trainer, TrainingSlot.trainer_id == Trainer.id)
            .join(User, Trainer.id == User.id)
            .where(
                TrainingSlot.trainer_id == trainer_id,
                TrainingSlot.starts_at >= week_start_dt,
                TrainingSlot.starts_at < week_end_dt,
            )
            .order_by(TrainingSlot.starts_at)
        )
        slots = await self._build_slot_read_rows(slot_stmt)
        slot_ids = [slot.id for slot in slots]
        if not slot_ids:
            return []

        attendee_stmt = (
            select(
                EnrollmentPlanItem.training_slot_id,
                EnrollmentPlanItem.id,
                EnrollmentPlanItem.enrollment_id,
                EnrollmentPlanItem.attendance_status,
                Client.id,
                User.first_name,
                User.last_name,
                Course.name,
            )
            .join(CourseEnrollment, EnrollmentPlanItem.enrollment_id == CourseEnrollment.id)
            .join(Client, CourseEnrollment.client_id == Client.id)
            .join(User, Client.id == User.id)
            .join(Course, CourseEnrollment.course_id == Course.id)
            .where(EnrollmentPlanItem.training_slot_id.in_(slot_ids))
            .order_by(EnrollmentPlanItem.training_slot_id, User.last_name, User.first_name)
        )
        attendees_map: dict[int, list[TrainingSlotAttendeeRead]] = defaultdict(list)
        result = await self._session.execute(attendee_stmt)
        for training_slot_id, plan_item_id, enrollment_id, attendance_status, client_id, first_name, last_name, course_name in result.all():
            attendees_map[training_slot_id].append(
                TrainingSlotAttendeeRead(
                    plan_item_id=plan_item_id,
                    enrollment_id=enrollment_id,
                    client_id=client_id,
                    client_name=f"{last_name} {first_name}",
                    course_name=course_name,
                    attendance_status=attendance_status,
                )
            )

        return [TrainerWeekSlotRead(**slot.model_dump(), attendees=attendees_map.get(slot.id, [])) for slot in slots]

    async def find_available_slot(self, activity_id: int, earliest_date: date) -> TrainingSlotRead | None:
        start_dt = datetime.combine(earliest_date, time.min)
        stmt = (
            select(TrainingSlot)
            .options(selectinload(TrainingSlot.activity), selectinload(TrainingSlot.trainer).selectinload(Trainer.user))
            .where(
                TrainingSlot.activity_id == activity_id,
                TrainingSlot.status == "open",
                TrainingSlot.starts_at >= start_dt,
                TrainingSlot.current_load < TrainingSlot.capacity,
            )
            .order_by(TrainingSlot.starts_at)
            .with_for_update(skip_locked=True)
        )
        slot = (await self._session.execute(stmt)).scalars().first()
        if slot is None:
            return None
        return TrainingSlotRead(
            id=slot.id,
            activity_id=slot.activity_id,
            activity_name=slot.activity.name,
            trainer_id=slot.trainer_id,
            trainer_name=f"{slot.trainer.user.last_name} {slot.trainer.user.first_name}",
            starts_at=slot.starts_at,
            ends_at=slot.ends_at,
            capacity=slot.capacity,
            current_load=slot.current_load,
            status=slot.status,
        )

    async def reserve_slot(self, slot_id: int) -> None:
        stmt = (
            update(TrainingSlot)
            .where(TrainingSlot.id == slot_id, TrainingSlot.current_load < TrainingSlot.capacity)
            .values(current_load=TrainingSlot.current_load + 1)
        )
        result = await self._session.execute(stmt)
        if result.rowcount == 0:
            exists = await self._session.get(TrainingSlot, slot_id)
            if exists is None:
                raise SlotNotFound
            raise PlanningFailed("slot is full")
