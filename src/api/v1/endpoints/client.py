from datetime import date, datetime, time, timedelta

from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, Depends, HTTPException
from starlette import status

from src.api.security.role_filter import get_current_client
from src.application.core.exceptions.training_center import EnrollmentAlreadyExists, PlanningFailed
from src.application.ports.services.enrollment_tc import EnrollmentServicePort
from src.application.schemas.client import ClientProfileRead
from src.application.schemas.enrollment import EnrollCourseRequest, EnrollmentRead, NormativeHistoryPoint, PlanItemRead
from src.application.schemas.questionnaire import QuestionnaireRead, QuestionnaireUpsert
from src.application.schemas.user import UserBaseSchema
from src.application.usecases.training_center import EnrollOnCourseUseCase, UpsertQuestionnaireUseCase


client_router = APIRouter(prefix="/client", tags=["client"], route_class=DishkaRoute)


@client_router.get("/profile", response_model=ClientProfileRead)
async def get_client_profile(
    enrollment_service: FromDishka[EnrollmentServicePort],
    user: UserBaseSchema = Depends(get_current_client),
):
    profile = await enrollment_service.get_client_profile(user.id)
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found")
    return profile


@client_router.get("/questionnaire", response_model=QuestionnaireRead)
async def get_questionnaire(
    enrollment_service: FromDishka[EnrollmentServicePort],
    user: UserBaseSchema = Depends(get_current_client),
):
    questionnaire = await enrollment_service.get_questionnaire(user.id)
    if questionnaire is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Questionnaire not filled yet")
    return questionnaire


@client_router.put("/questionnaire", response_model=QuestionnaireRead)
async def upsert_questionnaire(
    payload: QuestionnaireUpsert,
    usecase: FromDishka[UpsertQuestionnaireUseCase],
    user: UserBaseSchema = Depends(get_current_client),
):
    return await usecase(user.id, payload)


@client_router.post("/enrollments", response_model=EnrollmentRead)
async def enroll_on_course(
    payload: EnrollCourseRequest,
    usecase: FromDishka[EnrollOnCourseUseCase],
    user: UserBaseSchema = Depends(get_current_client),
):

    try:
        return await usecase(user.id, payload.course_id, payload.start_date or date.today())
    except EnrollmentAlreadyExists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Client already has active enrollment for this course")
    except PlanningFailed as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@client_router.get("/enrollments", response_model=list[EnrollmentRead])
async def list_client_enrollments(
    enrollment_service: FromDishka[EnrollmentServicePort],
    user: UserBaseSchema = Depends(get_current_client),
):
    return await enrollment_service.list_client_enrollments(user.id)


@client_router.get("/plan", response_model=list[PlanItemRead])
async def get_client_plan(
    enrollment_service: FromDishka[EnrollmentServicePort],
    enrollment_id: int | None = None,
    user: UserBaseSchema = Depends(get_current_client),
):
    return await enrollment_service.list_client_plan(user.id, enrollment_id=enrollment_id)


@client_router.get("/week-plan", response_model=list[PlanItemRead])
async def get_client_week_plan(
    week_start: date,
    enrollment_service: FromDishka[EnrollmentServicePort],
    enrollment_id: int | None = None,
    user: UserBaseSchema = Depends(get_current_client),
):
    start_at = datetime.combine(week_start, time.min)
    end_at = start_at + timedelta(days=7)
    items = await enrollment_service.list_client_plan(user.id, enrollment_id=enrollment_id)
    return [item for item in items if start_at <= item.planned_starts_at < end_at]


@client_router.get("/normatives", response_model=list[NormativeHistoryPoint])
async def get_normative_history(
    enrollment_service: FromDishka[EnrollmentServicePort],
    course_id: int | None = None,
    user: UserBaseSchema = Depends(get_current_client),
):
    return await enrollment_service.get_normative_history(user.id, course_id=course_id)
