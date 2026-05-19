from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.application.ports.repositories.catalog_tc import CatalogRepositoryPort
from src.application.ports.repositories.client import ClientRepositoryPort
from src.application.ports.repositories.content_tc import ContentRepositoryPort
from src.application.ports.repositories.enrollment_tc import EnrollmentRepositoryPort
from src.application.ports.repositories.personnel import EmployeeRepositoryPort, PositionRepositoryPort
from src.application.ports.repositories.role import RoleRepositoryPort
from src.application.ports.repositories.schedule_tc import ScheduleRepositoryPort
from src.application.ports.repositories.trainer_tc import TrainerRepositoryPort
from src.application.ports.repositories.user import UserRepositoryPort
from src.application.ports.repositories.user_session import UserSessionRepositoryPort
from src.application.ports.services.catalog_tc import CatalogServicePort
from src.application.ports.services.client import ClientServicePort
from src.application.ports.services.content_tc import ContentServicePort
from src.application.ports.services.enrollment_tc import EnrollmentServicePort
from src.application.ports.services.mailing.mail import MailingByMailServicePort
from src.application.ports.services.personnel import EmployeeServicePort, PositionServicePort
from src.application.ports.services.publisher import TaskPublisherPort
from src.application.ports.services.role import RoleServicePort
from src.application.ports.services.schedule_tc import ScheduleServicePort
from src.application.ports.services.security.jwt import JWTProcessorPort
from src.application.ports.services.security.password import PasswordProcessorPort
from src.application.ports.services.trainer_tc import TrainerServicePort
from src.application.ports.services.user import UserServicePort
from src.application.ports.services.user_session import UserSessionServicePort
from src.application.usecases.auth.expire import ExpireSessionUseCase
from src.application.usecases.auth.login import LoginUseCase
from src.application.usecases.auth.logout import LogoutAllUseCase, LogoutUseCase
from src.application.usecases.auth.refresh_tokens import RefreshTokensUseCase
from src.application.usecases.auth.signup import SignUpUseCase
from src.application.usecases.training_center import (
    CreateActivityUseCase,
    CreateArticleUseCase,
    CreateEmployeeUseCase,
    CreatePositionUseCase,
    CreateCourseUseCase,
    CreateNormativeUseCase,
    CreateTrainerUseCase,
    CreateWeeklySlotUseCase,
    DeleteWeeklySlotUseCase,
    DuplicateWeekScheduleUseCase,
    EnrollOnCourseUseCase,
    MarkAllNotificationsReadUseCase,
    MarkAttendanceUseCase,
    MarkNotificationReadUseCase,
    RecordNormativeResultsUseCase,
    UpdateArticleUseCase,
    UpdateTrainerProfileUseCase,
    UpsertQuestionnaireUseCase,
)
from src.infrastructure.core.settings import Settings, settings
from src.infrastructure.database.db import async_session_maker
from src.infrastructure.repositories.catalog_tc import CatalogRepository
from src.infrastructure.repositories.client import ClientRepository
from src.infrastructure.repositories.content_tc import ContentRepository
from src.infrastructure.repositories.enrollment_tc import EnrollmentRepository
from src.infrastructure.repositories.personnel import EmployeeRepository, PositionRepository
from src.infrastructure.repositories.role import RoleRepository
from src.infrastructure.repositories.schedule_tc import ScheduleRepository
from src.infrastructure.repositories.trainer_tc import TrainerRepository
from src.infrastructure.repositories.user import UserRepository
from src.infrastructure.repositories.user_session import UserSessionRepository
from src.infrastructure.services.catalog_tc import CatalogService
from src.infrastructure.services.client import ClientService
from src.infrastructure.services.content_tc import ContentService
from src.infrastructure.services.enrollment_tc import EnrollmentService
from src.infrastructure.services.mailing.mail import MailingByMailService
from src.infrastructure.services.personnel import EmployeeService, PositionService
from src.infrastructure.services.role import RoleService
from src.infrastructure.services.schedule_tc import ScheduleService
from src.infrastructure.services.security.jwt import JWTProcessor
from src.infrastructure.services.security.password import PasswordProcessor
from src.infrastructure.services.trainer_tc import TrainerService
from src.infrastructure.services.user import UserService
from src.infrastructure.services.user_session import UserSessionService
from src.infrastructure.taskiq.publisher import TaskiqPublisher


class SQLAlchemyProvider(Provider):
    @provide(scope=Scope.APP, provides=async_sessionmaker[AsyncSession])
    def provide_session_maker(self) -> async_sessionmaker[AsyncSession]:
        return async_session_maker

    @provide(scope=Scope.REQUEST, provides=AsyncSession)
    async def provide_session(self, session_maker: async_sessionmaker[AsyncSession]) -> AsyncSession:
        async with session_maker() as session:
            yield session


class ServicesProvider(Provider):
    scope = Scope.REQUEST

    user_service = provide(UserService, provides=UserServicePort)
    user_session_service = provide(UserSessionService, provides=UserSessionServicePort)
    client_service = provide(ClientService, provides=ClientServicePort)
    role_service = provide(RoleService, provides=RoleServicePort)
    catalog_service = provide(CatalogService, provides=CatalogServicePort)
    content_service = provide(ContentService, provides=ContentServicePort)
    schedule_service = provide(ScheduleService, provides=ScheduleServicePort)
    trainer_service = provide(TrainerService, provides=TrainerServicePort)
    enrollment_service = provide(EnrollmentService, provides=EnrollmentServicePort)
    position_service = provide(PositionService, provides=PositionServicePort)
    employee_service = provide(EmployeeService, provides=EmployeeServicePort)

    jwt_processor = provide(JWTProcessor, provides=JWTProcessorPort)
    password_processor = provide(PasswordProcessor, provides=PasswordProcessorPort)

    mailing_by_mail_service = provide(MailingByMailService, provides=MailingByMailServicePort)

    publisher = provide(TaskiqPublisher, provides=TaskPublisherPort)

class RepositoriesProvider(Provider):
    scope = Scope.REQUEST

    user_repo = provide(UserRepository, provides=UserRepositoryPort)
    user_session_repo = provide(UserSessionRepository, provides=UserSessionRepositoryPort)
    client_repo = provide(ClientRepository, provides=ClientRepositoryPort)
    role_repo = provide(RoleRepository, provides=RoleRepositoryPort)
    catalog_repo = provide(CatalogRepository, provides=CatalogRepositoryPort)
    content_repo = provide(ContentRepository, provides=ContentRepositoryPort)
    schedule_repo = provide(ScheduleRepository, provides=ScheduleRepositoryPort)
    trainer_repo = provide(TrainerRepository, provides=TrainerRepositoryPort)
    enrollment_repo = provide(EnrollmentRepository, provides=EnrollmentRepositoryPort)
    position_repo = provide(PositionRepository, provides=PositionRepositoryPort)
    employee_repo = provide(EmployeeRepository, provides=EmployeeRepositoryPort)


class UseCasesProvider(Provider):
    scope = Scope.REQUEST

    login_uc = provide(LoginUseCase)
    logout_uc = provide(LogoutUseCase)
    logout_all_uc = provide(LogoutAllUseCase)
    refresh_tokens_uc = provide(RefreshTokensUseCase)
    signup_uc = provide(SignUpUseCase)

    create_position_uc = provide(CreatePositionUseCase)
    create_employee_uc = provide(CreateEmployeeUseCase)
    create_activity_uc = provide(CreateActivityUseCase)
    create_normative_uc = provide(CreateNormativeUseCase)
    create_course_uc = provide(CreateCourseUseCase)
    create_article_uc = provide(CreateArticleUseCase)
    update_article_uc = provide(UpdateArticleUseCase)
    create_weekly_slot_uc = provide(CreateWeeklySlotUseCase)
    duplicate_week_schedule_uc = provide(DuplicateWeekScheduleUseCase)
    delete_weekly_slot_uc = provide(DeleteWeeklySlotUseCase)
    create_trainer_uc = provide(CreateTrainerUseCase)
    upsert_questionnaire_uc = provide(UpsertQuestionnaireUseCase)
    enroll_on_course_uc = provide(EnrollOnCourseUseCase)
    update_trainer_profile_uc = provide(UpdateTrainerProfileUseCase)
    mark_attendance_uc = provide(MarkAttendanceUseCase)
    record_normative_results_uc = provide(RecordNormativeResultsUseCase)
    mark_notification_read_uc = provide(MarkNotificationReadUseCase)
    mark_all_notifications_read_uc = provide(MarkAllNotificationsReadUseCase)

    expire_session_uc = provide(ExpireSessionUseCase)

class SettingsProvider(Provider):
    scope = Scope.APP

    @provide
    def cfg(self) -> Settings:
        return settings
