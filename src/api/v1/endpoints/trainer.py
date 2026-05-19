from datetime import date, datetime

from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, Depends, HTTPException
from starlette import status

from src.api.security.role_filter import get_current_trainer
from src.application.core.exceptions.training_center import EnrollmentNotFound, ForbiddenTrainerAccess, NormativeNotFound, PlanItemNotFound, TrainerNotFound
from src.application.ports.services.catalog_tc import CatalogServicePort
from src.application.ports.services.enrollment_tc import EnrollmentServicePort
from src.application.ports.services.schedule_tc import ScheduleServicePort
from src.application.ports.services.trainer_tc import TrainerServicePort
from src.application.schemas.catalog import NormativeRead
from src.application.schemas.client import ClientProfileRead
from src.application.schemas.enrollment import AttendanceMarkRequest, RecordNormativeResultsRequest
from src.application.schemas.schedule import TrainerWeekSlotRead, TrainingSlotRead
from src.application.schemas.trainer import TrainerRead, TrainerUpdate
from src.application.schemas.user import UserBaseSchema
from src.application.usecases.training_center import MarkAttendanceUseCase, RecordNormativeResultsUseCase, UpdateTrainerProfileUseCase


trainer_router = APIRouter(prefix="/trainer", tags=["trainer"], route_class=DishkaRoute)


@trainer_router.get("/profile", response_model=TrainerRead)
async def get_profile(
    trainer_service: FromDishka[TrainerServicePort],
    user: UserBaseSchema = Depends(get_current_trainer),
):
    trainer = await trainer_service.get(user.id)
    if trainer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trainer not found")
    return trainer


@trainer_router.patch("/profile", status_code=status.HTTP_204_NO_CONTENT)
async def update_profile(
    payload: TrainerUpdate,
    usecase: FromDishka[UpdateTrainerProfileUseCase],
    user: UserBaseSchema = Depends(get_current_trainer),
):
    try:
        await usecase(user.id, payload)
    except TrainerNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trainer not found")


@trainer_router.get("/slots", response_model=list[TrainingSlotRead])
async def list_own_slots(
    start_at: datetime,
    end_at: datetime,
    schedule_service: FromDishka[ScheduleServicePort],
    user: UserBaseSchema = Depends(get_current_trainer),
):
    return await schedule_service.list_slots(start_at, end_at, trainer_id=user.id)


@trainer_router.get("/week-schedule", response_model=list[TrainerWeekSlotRead])
async def get_week_schedule(
    week_start: date,
    schedule_service: FromDishka[ScheduleServicePort],
    user: UserBaseSchema = Depends(get_current_trainer),
):
    return await schedule_service.list_trainer_week_slots(user.id, week_start)


@trainer_router.get("/clients/{client_id}", response_model=ClientProfileRead)
async def get_client_profile_for_trainer(
    client_id: int,
    enrollment_service: FromDishka[EnrollmentServicePort],
    user: UserBaseSchema = Depends(get_current_trainer),
):
    try:
        profile = await enrollment_service.get_client_profile_for_trainer(user.id, client_id)
    except ForbiddenTrainerAccess:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No access to this client")
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found")
    return profile


@trainer_router.patch("/plan-items/{plan_item_id}/attendance", status_code=status.HTTP_204_NO_CONTENT)
async def mark_attendance(
    plan_item_id: int,
    payload: AttendanceMarkRequest,
    usecase: FromDishka[MarkAttendanceUseCase],
    user: UserBaseSchema = Depends(get_current_trainer),
):
    try:
        await usecase(plan_item_id, user.id, payload)
    except PlanItemNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan item not found")
    except ForbiddenTrainerAccess:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can mark only your own slot")


@trainer_router.get("/normatives/catalog", response_model=list[NormativeRead])
async def get_normatives_catalog(
    catalog_service: FromDishka[CatalogServicePort],
    user: UserBaseSchema = Depends(get_current_trainer),
):
    return await catalog_service.list_normatives()


@trainer_router.post("/normatives/results", status_code=status.HTTP_204_NO_CONTENT)
async def record_normatives(
    payload: RecordNormativeResultsRequest,
    usecase: FromDishka[RecordNormativeResultsUseCase],
    user: UserBaseSchema = Depends(get_current_trainer),
):
    try:
        await usecase(user.id, payload)
    except EnrollmentNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Active enrollment for client not found")
    except NormativeNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Normative not found")
