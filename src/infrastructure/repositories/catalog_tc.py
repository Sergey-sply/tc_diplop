from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.application.ports.repositories.catalog_tc import CatalogRepositoryPort
from src.application.schemas.catalog import (
    ActivityCreate,
    ActivityRead,
    CourseCreate,
    CourseRead,
    CourseShortRead,
    CourseStepRead,
    NormativeCreate,
    NormativeRead,
)
from src.infrastructure.database.models import Course, CourseStep, NormativeDefinition, TrainingActivity


class CatalogRepository(CatalogRepositoryPort):
    def __init__(self, session: AsyncSession):
        self._session = session

    async def create_activity(self, data: ActivityCreate) -> ActivityRead:
        obj = TrainingActivity(**data.model_dump())
        self._session.add(obj)
        await self._session.flush()
        await self._session.refresh(obj)
        return ActivityRead.model_validate(obj, from_attributes=True)

    async def list_activities(self) -> list[ActivityRead]:
        result = await self._session.execute(select(TrainingActivity).order_by(TrainingActivity.name))
        return [ActivityRead.model_validate(x, from_attributes=True) for x in result.scalars().all()]

    async def create_normative(self, data: NormativeCreate) -> NormativeRead:
        obj = NormativeDefinition(**data.model_dump())
        self._session.add(obj)
        await self._session.flush()
        await self._session.refresh(obj)
        return NormativeRead.model_validate(obj, from_attributes=True)

    async def list_normatives(self) -> list[NormativeRead]:
        result = await self._session.execute(select(NormativeDefinition).order_by(NormativeDefinition.name))
        return [NormativeRead.model_validate(x, from_attributes=True) for x in result.scalars().all()]

    async def create_course(self, data: CourseCreate) -> CourseRead:
        course = Course(
            name=data.name,
            description=data.description,
            duration_days=len(data.steps),
            min_rest_days=1,
            max_gap_days=30,
            is_active=data.is_active,
        )
        self._session.add(course)
        await self._session.flush()

        for idx, step in enumerate(data.steps, start=1):
            self._session.add(
                CourseStep(
                    course_id=course.id,
                    activity_id=step.activity_id,
                    sequence_no=idx,
                    title=step.title,
                    notes=step.notes,
                )
            )

        await self._session.flush()
        loaded = await self.get_course(course.id)
        assert loaded is not None
        return loaded

    async def get_course(self, course_id: int) -> CourseRead | None:
        stmt = (
            select(Course)
            .options(selectinload(Course.steps).selectinload(CourseStep.activity))
            .where(Course.id == course_id)
        )
        result = await self._session.execute(stmt)
        course = result.scalar_one_or_none()
        if course is None:
            return None

        steps = [
            CourseStepRead(
                id=step.id,
                sequence_no=step.sequence_no,
                activity_id=step.activity_id,
                activity_name=step.activity.name,
                title=step.title,
                notes=step.notes,
            )
            for step in course.steps
        ]
        return CourseRead(
            id=course.id,
            name=course.name,
            description=course.description,
            session_count=course.duration_days,
            is_active=course.is_active,
            steps=steps,
        )

    async def list_courses(self, active_only: bool = True) -> list[CourseShortRead]:
        stmt = select(Course).order_by(Course.name)
        if active_only:
            stmt = stmt.where(Course.is_active.is_(True))
        result = await self._session.execute(stmt)
        courses = result.scalars().all()
        return [
            CourseShortRead(
                id=x.id,
                name=x.name,
                description=x.description,
                session_count=x.duration_days,
                is_active=x.is_active,
            )
            for x in courses
        ]
