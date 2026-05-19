from datetime import date

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.application.core.exceptions.training_center import EnrollmentNotFound, ForbiddenTrainerAccess, NormativeNotFound, PlanItemNotFound
from src.application.ports.repositories.enrollment_tc import EnrollmentRepositoryPort
from src.application.schemas.client import ClientProfileRead
from src.application.schemas.enrollment import EnrollmentRead, NormativeHistoryPoint, PlanItemRead, RecordNormativeResultsRequest
from src.application.schemas.questionnaire import QuestionnaireRead, QuestionnaireUpsert
from src.infrastructure.database.models import (
    Client,
    ClientQuestionnaire,
    Course,
    CourseEnrollment,
    CourseStep,
    EnrollmentPlanItem,
    NormativeAttempt,
    NormativeAttemptResult,
    NormativeDefinition,
    Trainer,
    TrainingActivity,
    TrainingSlot,
    User,
)


class EnrollmentRepository(EnrollmentRepositoryPort):
    def __init__(self, session: AsyncSession):
        self._session = session

    async def enrollment_exists(self, client_id: int, course_id: int) -> bool:
        stmt = select(exists().where(
            CourseEnrollment.client_id == client_id,
            CourseEnrollment.course_id == course_id,
            CourseEnrollment.status == "active",
        ))
        return bool((await self._session.execute(stmt)).scalar())

    async def create_enrollment(self, client_id: int, course_id: int, start_date: date) -> EnrollmentRead:
        obj = CourseEnrollment(client_id=client_id, course_id=course_id, start_date=start_date, status="active")
        self._session.add(obj)
        await self._session.flush()
        course = await self._session.get(Course, course_id)
        return EnrollmentRead(
            id=obj.id,
            client_id=obj.client_id,
            course_id=obj.course_id,
            course_name=course.name if course else "",
            start_date=obj.start_date,
            end_date=obj.end_date,
            status=obj.status,
        )

    async def create_plan_items(self, items: list[dict]) -> list[int]:
        created_ids = []
        for item in items:
            obj = EnrollmentPlanItem(**item)
            self._session.add(obj)
            await self._session.flush()
            created_ids.append(obj.id)
        return created_ids

    async def list_client_enrollments(self, client_id: int) -> list[EnrollmentRead]:
        stmt = (
            select(CourseEnrollment, Course.name)
            .join(Course, CourseEnrollment.course_id == Course.id)
            .where(CourseEnrollment.client_id == client_id)
            .order_by(CourseEnrollment.created.desc())
        )
        rows = []
        for enrollment, course_name in (await self._session.execute(stmt)).all():
            rows.append(
                EnrollmentRead(
                    id=enrollment.id,
                    client_id=enrollment.client_id,
                    course_id=enrollment.course_id,
                    course_name=course_name,
                    start_date=enrollment.start_date,
                    end_date=enrollment.end_date,
                    status=enrollment.status,
                )
            )
        return rows

    async def list_client_plan(self, client_id: int, enrollment_id: int | None = None) -> list[PlanItemRead]:
        stmt = (
            select(
                EnrollmentPlanItem,
                TrainingActivity.name,
                CourseStep.title,
                User.first_name,
                User.last_name,
                TrainingSlot.id,
                TrainingSlot.trainer_id,
            )
            .join(CourseEnrollment, EnrollmentPlanItem.enrollment_id == CourseEnrollment.id)
            .join(TrainingActivity, EnrollmentPlanItem.activity_id == TrainingActivity.id)
            .join(CourseStep, EnrollmentPlanItem.course_step_id == CourseStep.id)
            .join(TrainingSlot, EnrollmentPlanItem.training_slot_id == TrainingSlot.id)
            .join(Trainer, TrainingSlot.trainer_id == Trainer.id)
            .join(User, Trainer.id == User.id)
            .where(CourseEnrollment.client_id == client_id)
            .order_by(EnrollmentPlanItem.planned_starts_at)
        )
        if enrollment_id is not None:
            stmt = stmt.where(EnrollmentPlanItem.enrollment_id == enrollment_id)
        result = await self._session.execute(stmt)
        rows = []
        for item, activity_name, step_title, first_name, last_name, slot_id, trainer_id in result.all():
            rows.append(
                PlanItemRead(
                    id=item.id,
                    enrollment_id=item.enrollment_id,
                    sequence_no=item.sequence_no,
                    activity_id=item.activity_id,
                    activity_name=activity_name,
                    step_title=step_title,
                    planned_starts_at=item.planned_starts_at,
                    planned_ends_at=item.planned_ends_at,
                    attendance_status=item.attendance_status,
                    trainer_id=trainer_id,
                    trainer_name=f"{last_name} {first_name}",
                    slot_id=slot_id,
                )
            )
        return rows

    async def _get_plan_item_for_trainer(self, plan_item_id: int, trainer_id: int) -> EnrollmentPlanItem:
        stmt = (
            select(EnrollmentPlanItem)
            .options(
                selectinload(EnrollmentPlanItem.enrollment),
                selectinload(EnrollmentPlanItem.training_slot),
                selectinload(EnrollmentPlanItem.normative_attempt),
            )
            .join(TrainingSlot, EnrollmentPlanItem.training_slot_id == TrainingSlot.id)
            .where(EnrollmentPlanItem.id == plan_item_id)
        )
        plan_item = (await self._session.execute(stmt)).scalar_one_or_none()
        if plan_item is None:
            raise PlanItemNotFound
        if plan_item.training_slot.trainer_id != trainer_id:
            raise ForbiddenTrainerAccess
        return plan_item

    async def mark_attendance(self, plan_item_id: int, trainer_id: int, attendance_status: str, notes: str | None = None) -> None:
        plan_item = await self._get_plan_item_for_trainer(plan_item_id, trainer_id)
        plan_item.attendance_status = attendance_status
        plan_item.notes = notes
        from datetime import datetime, timezone
        plan_item.trainer_marked_at = datetime.now(timezone.utc)
        await self._session.flush()

    async def record_normatives(self, trainer_id: int, payload: RecordNormativeResultsRequest) -> None:
        enrollment_stmt = (
            select(CourseEnrollment)
            .where(
                CourseEnrollment.client_id == payload.client_id,
                CourseEnrollment.status == "active",
            )
            .order_by(CourseEnrollment.created.desc())
        )
        enrollment = (await self._session.execute(enrollment_stmt)).scalars().first()
        if enrollment is None:
            raise EnrollmentNotFound

        normative_ids = [value.normative_id for value in payload.results]
        if normative_ids:
            existing_normative_ids = set(
                (await self._session.execute(
                    select(NormativeDefinition.id).where(NormativeDefinition.id.in_(normative_ids))
                )).scalars().all()
            )
            if len(existing_normative_ids) != len(set(normative_ids)):
                raise NormativeNotFound

        attempt = NormativeAttempt(
            plan_item_id=None,
            enrollment_id=enrollment.id,
            client_id=payload.client_id,
            trainer_id=trainer_id,
            notes=payload.notes,
        )
        self._session.add(attempt)
        await self._session.flush()

        for value in payload.results:
            self._session.add(
                NormativeAttemptResult(
                    attempt_id=attempt.id,
                    normative_id=value.normative_id,
                    numeric_value=value.numeric_value,
                    text_value=value.text_value,
                    passed=value.passed,
                )
            )
        await self._session.flush()

    async def get_normative_history(self, client_id: int, course_id: int | None = None) -> list[NormativeHistoryPoint]:
        stmt = (
            select(
                NormativeAttempt.plan_item_id,
                Course.id,
                Course.name,
                NormativeAttempt.recorded_at,
                NormativeDefinition.id,
                NormativeDefinition.name,
                NormativeDefinition.unit,
                NormativeAttemptResult.numeric_value,
                NormativeAttemptResult.text_value,
                NormativeAttemptResult.passed,
            )
            .join(NormativeAttemptResult, NormativeAttemptResult.attempt_id == NormativeAttempt.id)
            .join(NormativeDefinition, NormativeAttemptResult.normative_id == NormativeDefinition.id)
            .join(CourseEnrollment, NormativeAttempt.enrollment_id == CourseEnrollment.id)
            .join(Course, CourseEnrollment.course_id == Course.id)
            .where(CourseEnrollment.client_id == client_id)
            .order_by(NormativeAttempt.recorded_at, NormativeDefinition.name)
        )
        if course_id is not None:
            stmt = stmt.where(Course.id == course_id)
        result = await self._session.execute(stmt)
        return [
            NormativeHistoryPoint(
                plan_item_id=plan_item_id,
                course_id=course_id_value,
                course_name=course_name,
                recorded_at=recorded_at,
                normative_id=norm_id,
                normative_name=norm_name,
                unit=unit,
                numeric_value=float(numeric_value) if numeric_value is not None else None,
                text_value=text_value,
                passed=passed,
            )
            for plan_item_id, course_id_value, course_name, recorded_at, norm_id, norm_name, unit, numeric_value, text_value, passed in result.all()
        ]

    async def _build_client_profile(self, client_id: int) -> ClientProfileRead | None:
        stmt = (
            select(User, ClientQuestionnaire)
            .select_from(Client)
            .join(User, User.id == Client.id)
            .outerjoin(ClientQuestionnaire, ClientQuestionnaire.client_id == Client.id)
            .where(Client.id == client_id)
        )
        row = (await self._session.execute(stmt)).first()
        if row is None:
            return None
        user, questionnaire = row
        active_courses_stmt = (
            select(Course.name)
            .join(CourseEnrollment, CourseEnrollment.course_id == Course.id)
            .where(CourseEnrollment.client_id == client_id, CourseEnrollment.status == "active")
            .order_by(Course.name)
        )
        active_courses = list((await self._session.execute(active_courses_stmt)).scalars().all())
        return ClientProfileRead(
            id=user.id,
            first_name=user.first_name,
            last_name=user.last_name,
            middle_name=user.middle_name,
            email=user.email,
            birth_date=questionnaire.birth_date.isoformat() if questionnaire and questionnaire.birth_date else None,
            phone=questionnaire.phone if questionnaire else None,
            height_cm=questionnaire.height_cm if questionnaire else None,
            weight_kg=float(questionnaire.weight_kg) if questionnaire and questionnaire.weight_kg is not None else None,
            emergency_contact_name=questionnaire.emergency_contact_name if questionnaire else None,
            emergency_contact_phone=questionnaire.emergency_contact_phone if questionnaire else None,
            medical_notes=questionnaire.medical_notes if questionnaire else None,
            active_courses=active_courses,
        )

    async def get_client_profile(self, client_id: int) -> ClientProfileRead | None:
        return await self._build_client_profile(client_id)

    async def get_client_profile_for_trainer(self, trainer_id: int, client_id: int) -> ClientProfileRead | None:
        access_stmt = (
            select(EnrollmentPlanItem.id)
            .join(TrainingSlot, EnrollmentPlanItem.training_slot_id == TrainingSlot.id)
            .join(CourseEnrollment, EnrollmentPlanItem.enrollment_id == CourseEnrollment.id)
            .where(TrainingSlot.trainer_id == trainer_id, CourseEnrollment.client_id == client_id)
            .limit(1)
        )
        has_access = (await self._session.execute(access_stmt)).scalar_one_or_none()
        if has_access is None:
            raise ForbiddenTrainerAccess
        return await self._build_client_profile(client_id)

    async def upsert_questionnaire(self, client_id: int, data: QuestionnaireUpsert) -> QuestionnaireRead:
        obj = await self._session.get(ClientQuestionnaire, client_id)
        if obj is None:
            obj = ClientQuestionnaire(client_id=client_id, **data.model_dump())
            self._session.add(obj)
        else:
            for key, value in data.model_dump().items():
                setattr(obj, key, value)
        await self._session.flush()
        return QuestionnaireRead(client_id=obj.client_id, **data.model_dump())

    async def get_questionnaire(self, client_id: int) -> QuestionnaireRead | None:
        obj = await self._session.get(ClientQuestionnaire, client_id)
        if obj is None:
            return None
        return QuestionnaireRead(
            client_id=obj.client_id,
            birth_date=obj.birth_date,
            phone=obj.phone,
            height_cm=obj.height_cm,
            weight_kg=float(obj.weight_kg) if obj.weight_kg is not None else None,
            emergency_contact_name=obj.emergency_contact_name,
            emergency_contact_phone=obj.emergency_contact_phone,
            medical_notes=obj.medical_notes,
            additional_data=obj.additional_data,
        )
