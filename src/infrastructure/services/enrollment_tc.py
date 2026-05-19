from datetime import date

from src.application.ports.repositories.enrollment_tc import EnrollmentRepositoryPort
from src.application.ports.services.enrollment_tc import EnrollmentServicePort
from src.application.schemas.client import ClientProfileRead
from src.application.schemas.enrollment import EnrollmentRead, NormativeHistoryPoint, PlanItemRead, RecordNormativeResultsRequest
from src.application.schemas.questionnaire import QuestionnaireRead, QuestionnaireUpsert


class EnrollmentService(EnrollmentServicePort):
    def __init__(self, repo: EnrollmentRepositoryPort):
        self.repo = repo

    async def enrollment_exists(self, client_id: int, course_id: int) -> bool:
        return await self.repo.enrollment_exists(client_id, course_id)

    async def create_enrollment(self, client_id: int, course_id: int, start_date: date) -> EnrollmentRead:
        return await self.repo.create_enrollment(client_id, course_id, start_date)

    async def create_plan_items(self, items: list[dict]) -> list[int]:
        return await self.repo.create_plan_items(items)

    async def list_client_enrollments(self, client_id: int) -> list[EnrollmentRead]:
        return await self.repo.list_client_enrollments(client_id)

    async def list_client_plan(self, client_id: int, enrollment_id: int | None = None) -> list[PlanItemRead]:
        return await self.repo.list_client_plan(client_id, enrollment_id=enrollment_id)

    async def mark_attendance(self, plan_item_id: int, trainer_id: int, attendance_status: str, notes: str | None = None) -> None:
        return await self.repo.mark_attendance(plan_item_id, trainer_id, attendance_status, notes=notes)

    async def record_normatives(self, trainer_id: int, payload: RecordNormativeResultsRequest) -> None:
        return await self.repo.record_normatives(trainer_id, payload)

    async def get_normative_history(self, client_id: int, course_id: int | None = None) -> list[NormativeHistoryPoint]:
        return await self.repo.get_normative_history(client_id, course_id=course_id)

    async def upsert_questionnaire(self, client_id: int, data: QuestionnaireUpsert) -> QuestionnaireRead:
        return await self.repo.upsert_questionnaire(client_id, data)

    async def get_questionnaire(self, client_id: int) -> QuestionnaireRead | None:
        return await self.repo.get_questionnaire(client_id)

    async def get_client_profile(self, client_id: int) -> ClientProfileRead | None:
        return await self.repo.get_client_profile(client_id)

    async def get_client_profile_for_trainer(self, trainer_id: int, client_id: int) -> ClientProfileRead | None:
        return await self.repo.get_client_profile_for_trainer(trainer_id, client_id)
