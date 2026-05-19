from datetime import date, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from src.application.core.exceptions.training_center import EnrollmentAlreadyExists, PlanningFailed
from src.application.ports.services.catalog_tc import CatalogServicePort
from src.application.ports.services.client import ClientServicePort
from src.application.ports.services.content_tc import ContentServicePort
from src.application.ports.services.enrollment_tc import EnrollmentServicePort
from src.application.ports.services.personnel import EmployeeServicePort, PositionServicePort
from src.application.ports.services.publisher import TaskPublisherPort
from src.application.ports.services.role import RoleServicePort
from src.application.ports.services.schedule_tc import ScheduleServicePort
from src.application.ports.services.trainer_tc import TrainerServicePort
from src.application.ports.services.user import UserServicePort
from src.application.schemas.catalog import ActivityCreate, CourseCreate, NormativeCreate
from src.application.schemas.content import ArticleCreate, ArticleRead, ArticleUpdate
from src.application.schemas.mailing import MailMessage
from src.application.schemas.personnel import EmployeeCreate, EmployeeRead, PositionCreate, PositionRead
from src.application.schemas.enrollment import AttendanceMarkRequest, EnrollmentRead, RecordNormativeResultsRequest
from src.application.schemas.questionnaire import QuestionnaireRead, QuestionnaireUpsert
from src.application.schemas.schedule import DuplicateWeekScheduleResult, WeeklyScheduleSlotCreate
from src.application.schemas.trainer import TrainerCreate, TrainerUpdate


class CreatePositionUseCase:
    def __init__(self, position_service: PositionServicePort, session: AsyncSession):
        self.position_service = position_service
        self._session = session

    async def __call__(self, data: PositionCreate) -> PositionRead:
        async with self._session.begin():
            return await self.position_service.create(data)


class CreateEmployeeUseCase:
    def __init__(self, employee_service: EmployeeServicePort, session: AsyncSession):
        self.employee_service = employee_service
        self._session = session

    async def __call__(self, data: EmployeeCreate) -> EmployeeRead:
        async with self._session.begin():
            return await self.employee_service.create(data)


class CreateActivityUseCase:
    def __init__(self, catalog_service: CatalogServicePort, session: AsyncSession):
        self.catalog_service = catalog_service
        self._session = session

    async def __call__(self, data: ActivityCreate):
        async with self._session.begin():
            return await self.catalog_service.create_activity(data)


class CreateNormativeUseCase:
    def __init__(self, catalog_service: CatalogServicePort, session: AsyncSession):
        self.catalog_service = catalog_service
        self._session = session

    async def __call__(self, data: NormativeCreate):
        async with self._session.begin():
            return await self.catalog_service.create_normative(data)


class CreateCourseUseCase:
    def __init__(self, catalog_service: CatalogServicePort, session: AsyncSession):
        self.catalog_service = catalog_service
        self._session = session

    async def __call__(self, data: CourseCreate):
        async with self._session.begin():
            return await self.catalog_service.create_course(data)


class CreateWeeklySlotUseCase:
    def __init__(self, schedule_service: ScheduleServicePort, session: AsyncSession):
        self.schedule_service = schedule_service
        self._session = session

    async def __call__(self, data: WeeklyScheduleSlotCreate):
        async with self._session.begin():
            return await self.schedule_service.create_weekly_slot(data)


class DuplicateWeekScheduleUseCase:
    def __init__(self, schedule_service: ScheduleServicePort, session: AsyncSession):
        self.schedule_service = schedule_service
        self._session = session

    async def __call__(self, source_week_start: date, target_week_start: date) -> DuplicateWeekScheduleResult:
        async with self._session.begin():
            return await self.schedule_service.duplicate_week_schedule(source_week_start, target_week_start)


class DeleteWeeklySlotUseCase:
    def __init__(self, schedule_service: ScheduleServicePort, session: AsyncSession):
        self.schedule_service = schedule_service
        self._session = session

    async def __call__(self, slot_id: int):
        async with self._session.begin():
            await self.schedule_service.delete_slot(slot_id)


class CreateTrainerUseCase:
    def __init__(
        self,
        trainer_service: TrainerServicePort,
        employee_service: EmployeeServicePort,
        role_service: RoleServicePort,
        session: AsyncSession,
    ):
        self.trainer_service = trainer_service
        self.employee_service = employee_service
        self.role_service = role_service
        self._session = session

    async def __call__(self, data: TrainerCreate):
        async with self._session.begin():
            await self.employee_service.ensure_for_position(user_id=data.user_id, position_name="trainer")
            trainer = await self.trainer_service.create(data)
            await self.role_service.add_role(user_id=data.user_id, role="trainer")
            return trainer


class UpdateTrainerProfileUseCase:
    def __init__(self, trainer_service: TrainerServicePort, session: AsyncSession):
        self.trainer_service = trainer_service
        self._session = session

    async def __call__(self, trainer_id: int, data: TrainerUpdate):
        async with self._session.begin():
            await self.trainer_service.update(trainer_id, data)


class UpsertQuestionnaireUseCase:
    def __init__(self, enrollment_service: EnrollmentServicePort, session: AsyncSession):
        self.enrollment_service = enrollment_service
        self._session = session

    async def __call__(self, client_id: int, data: QuestionnaireUpsert) -> QuestionnaireRead:
        async with self._session.begin():
            return await self.enrollment_service.upsert_questionnaire(client_id, data)


class EnrollOnCourseUseCase:
    def __init__(
        self,
        catalog_service: CatalogServicePort,
        schedule_service: ScheduleServicePort,
        enrollment_service: EnrollmentServicePort,
        client_service: ClientServicePort,
        user_service: UserServicePort,
        content_service: ContentServicePort,
        publisher: TaskPublisherPort,
        session: AsyncSession,
    ):
        self.catalog_service = catalog_service
        self.schedule_service = schedule_service
        self.enrollment_service = enrollment_service
        self.client_service = client_service
        self.user_service = user_service
        self.content_service = content_service
        self.publisher = publisher
        self._session = session

    async def __call__(self, client_id: int, course_id: int, start_date: date) -> EnrollmentRead:
        async with self._session.begin():
            await self.client_service.lock_client(client_id)
            if await self.enrollment_service.enrollment_exists(client_id, course_id):
                raise EnrollmentAlreadyExists

            course = await self.catalog_service.get_course(course_id)
            if course is None:
                raise PlanningFailed("course not found")

            enrollment = await self.enrollment_service.create_enrollment(client_id, course_id, start_date)
            items: list[dict] = []
            trainer_ids: set[int] = set()
            previous_training_date: date | None = None

            for step in course.steps:
                earliest_date = start_date if previous_training_date is None else previous_training_date + timedelta(days=1)
                slot = await self.schedule_service.find_available_slot(step.activity_id, earliest_date)
                if slot is None:
                    raise PlanningFailed(f"No available slot for activity #{step.activity_id} starting from {earliest_date}")

                await self.schedule_service.reserve_slot(slot.id)
                trainer_ids.add(slot.trainer_id)
                items.append(
                    {
                        "enrollment_id": enrollment.id,
                        "course_step_id": step.id,
                        "training_slot_id": slot.id,
                        "activity_id": step.activity_id,
                        "sequence_no": step.sequence_no,
                        "planned_starts_at": slot.starts_at,
                        "planned_ends_at": slot.ends_at,
                        "attendance_status": "scheduled",
                    }
                )
                previous_training_date = slot.starts_at.date()

            await self.enrollment_service.create_plan_items(items)

            await self.content_service.create_notification(
                user_id=client_id,
                title="Запись на курс подтверждена",
                message=f"Вы успешно записаны на курс «{course.name}». Расписание уже сформировано.",
                kind="enrollment_created",
                payload={"course_id": course.id, "enrollment_id": enrollment.id},
            )
            user = await self.user_service.get_full_info_by_id(client_id)
            msg = MailMessage(
                to=user.email,
                subject="Уведомление об успешной записи",
                content=f"Здравствуйте, {user.first_name}, Вы успешно записаны на курс!",
            )
            await self.publisher.send_mail(user_id=client_id, msg=msg)

            for trainer_id in trainer_ids:
                await self.content_service.create_notification(
                    user_id=trainer_id,
                    title="Новый клиент в расписании",
                    message=f"Клиент #{client_id} был автоматически распределен на занятия курса «{course.name}». Откройте расписание недели и изучите анкету клиента.",
                    kind="trainer_new_client",
                    payload={"course_id": course.id, "client_id": client_id, "enrollment_id": enrollment.id},
                )
            return enrollment


class MarkAttendanceUseCase:
    def __init__(self, enrollment_service: EnrollmentServicePort, session: AsyncSession):
        self.enrollment_service = enrollment_service
        self._session = session

    async def __call__(self, plan_item_id: int, trainer_id: int, payload: AttendanceMarkRequest):
        async with self._session.begin():
            await self.enrollment_service.mark_attendance(
                plan_item_id=plan_item_id,
                trainer_id=trainer_id,
                attendance_status=payload.attendance_status,
                notes=payload.notes,
            )


class RecordNormativeResultsUseCase:
    def __init__(self, enrollment_service: EnrollmentServicePort, session: AsyncSession):
        self.enrollment_service = enrollment_service
        self._session = session

    async def __call__(self, trainer_id: int, payload: RecordNormativeResultsRequest):
        async with self._session.begin():
            await self.enrollment_service.record_normatives(trainer_id, payload)


class CreateArticleUseCase:
    def __init__(self, content_service: ContentServicePort, session: AsyncSession):
        self.content_service = content_service
        self._session = session

    async def __call__(self, data: ArticleCreate) -> ArticleRead:
        async with self._session.begin():
            return await self.content_service.create_article(data)


class UpdateArticleUseCase:
    def __init__(self, content_service: ContentServicePort, session: AsyncSession):
        self.content_service = content_service
        self._session = session

    async def __call__(self, article_id: int, data: ArticleUpdate) -> ArticleRead | None:
        async with self._session.begin():
            return await self.content_service.update_article(article_id, data)


class MarkNotificationReadUseCase:
    def __init__(self, content_service: ContentServicePort, session: AsyncSession):
        self.content_service = content_service
        self._session = session

    async def __call__(self, user_id: int, notification_id: int) -> bool:
        async with self._session.begin():
            return await self.content_service.mark_notification_read(user_id, notification_id)


class MarkAllNotificationsReadUseCase:
    def __init__(self, content_service: ContentServicePort, session: AsyncSession):
        self.content_service = content_service
        self._session = session

    async def __call__(self, user_id: int) -> int:
        async with self._session.begin():
            return await self.content_service.mark_all_notifications_read(user_id)
