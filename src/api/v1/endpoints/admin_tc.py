from datetime import date, datetime, time, timedelta

from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, Depends, HTTPException
from starlette import status

from src.api.security.role_filter import get_current_admin
from src.application.core.exceptions.training_center import PlanningFailed, SlotNotFound, SlotTemplateOverlap
from src.application.ports.services.catalog_tc import CatalogServicePort
from src.application.ports.services.schedule_tc import ScheduleServicePort
from src.application.ports.services.personnel import EmployeeServicePort, PositionServicePort
from src.application.ports.services.trainer_tc import TrainerServicePort
from src.application.schemas.catalog import ActivityCreate, ActivityRead, CourseCreate, CourseRead, CourseShortRead, NormativeCreate, NormativeRead
from src.application.schemas.schedule import DuplicateWeekScheduleRequest, DuplicateWeekScheduleResult, TrainingSlotRead, WeeklyScheduleSlotCreate
from src.application.schemas.personnel import EmployeeCreate, EmployeeRead, PositionCreate, PositionRead
from src.application.schemas.trainer import TrainerCreate, TrainerRead
from src.application.schemas.user import UserBaseSchema
from src.application.usecases.training_center import (
    CreateActivityUseCase,
    CreateEmployeeUseCase,
    CreatePositionUseCase,
    CreateCourseUseCase,
    CreateNormativeUseCase,
    CreateTrainerUseCase,
    CreateWeeklySlotUseCase,
    DeleteWeeklySlotUseCase,
    DuplicateWeekScheduleUseCase,
)


admin_router = APIRouter(prefix="/admin", tags=["admin"], route_class=DishkaRoute)


@admin_router.get("/positions", response_model=list[PositionRead])
async def list_positions(
    position_service: FromDishka[PositionServicePort],
    _: UserBaseSchema = Depends(get_current_admin),
):
    return await position_service.list()


@admin_router.post("/positions", response_model=PositionRead)
async def create_position(
    payload: PositionCreate,
    usecase: FromDishka[CreatePositionUseCase],
    _: UserBaseSchema = Depends(get_current_admin),
):
    return await usecase(payload)


@admin_router.get("/employees", response_model=list[EmployeeRead])
async def list_employees(
    employee_service: FromDishka[EmployeeServicePort],
    _: UserBaseSchema = Depends(get_current_admin),
):
    return await employee_service.list()


@admin_router.post("/employees", response_model=EmployeeRead)
async def create_employee(
    payload: EmployeeCreate,
    usecase: FromDishka[CreateEmployeeUseCase],
    _: UserBaseSchema = Depends(get_current_admin),
):
    return await usecase(payload)


@admin_router.get("/activities", response_model=list[ActivityRead])
async def list_activities(
    catalog_service: FromDishka[CatalogServicePort],
    _: UserBaseSchema = Depends(get_current_admin),
):
    return await catalog_service.list_activities()


@admin_router.post("/activities", response_model=ActivityRead)
async def create_activity(
    payload: ActivityCreate,
    usecase: FromDishka[CreateActivityUseCase],
    _: UserBaseSchema = Depends(get_current_admin),
):
    return await usecase(payload)


@admin_router.get("/normatives", response_model=list[NormativeRead])
async def list_normatives(
    catalog_service: FromDishka[CatalogServicePort],
    _: UserBaseSchema = Depends(get_current_admin),
):
    return await catalog_service.list_normatives()


@admin_router.post("/normatives", response_model=NormativeRead)
async def create_normative(
    payload: NormativeCreate,
    usecase: FromDishka[CreateNormativeUseCase],
    _: UserBaseSchema = Depends(get_current_admin),
):
    return await usecase(payload)


@admin_router.get("/courses", response_model=list[CourseShortRead])
async def list_courses(
    catalog_service: FromDishka[CatalogServicePort],
    _: UserBaseSchema = Depends(get_current_admin),
):
    return await catalog_service.list_courses(active_only=False)


@admin_router.get("/courses/{course_id}", response_model=CourseRead)
async def get_course(
    course_id: int,
    catalog_service: FromDishka[CatalogServicePort],
    _: UserBaseSchema = Depends(get_current_admin),
):
    course = await catalog_service.get_course(course_id)
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")
    return course


@admin_router.post("/courses", response_model=CourseRead)
async def create_course(
    payload: CourseCreate,
    usecase: FromDishka[CreateCourseUseCase],
    _: UserBaseSchema = Depends(get_current_admin),
):
    return await usecase(payload)


@admin_router.get("/trainers", response_model=list[TrainerRead])
async def list_trainers(
    trainer_service: FromDishka[TrainerServicePort],
    _: UserBaseSchema = Depends(get_current_admin),
):
    return await trainer_service.list()


@admin_router.post("/trainers", response_model=TrainerRead)
async def create_trainer(
    payload: TrainerCreate,
    usecase: FromDishka[CreateTrainerUseCase],
    _: UserBaseSchema = Depends(get_current_admin),
):
    return await usecase(payload)


@admin_router.get("/weekly-schedule", response_model=list[TrainingSlotRead])
async def list_weekly_schedule(
    week_start: date,
    schedule_service: FromDishka[ScheduleServicePort],
    _: UserBaseSchema = Depends(get_current_admin),
):
    start_at = datetime.combine(week_start, time.min)
    end_at = start_at + timedelta(days=7)
    return await schedule_service.list_slots(start_at, end_at)


@admin_router.post("/weekly-schedule/slots", response_model=TrainingSlotRead)
async def create_weekly_slot(
    payload: WeeklyScheduleSlotCreate,
    usecase: FromDishka[CreateWeeklySlotUseCase],
    _: UserBaseSchema = Depends(get_current_admin),
):
    try:
        return await usecase(payload)
    except SlotTemplateOverlap:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Trainer already has overlapping slot")
    except PlanningFailed as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@admin_router.delete("/weekly-schedule/slots/{slot_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_weekly_slot(
    slot_id: int,
    usecase: FromDishka[DeleteWeeklySlotUseCase],
    _: UserBaseSchema = Depends(get_current_admin),
):
    try:
        await usecase(slot_id)
    except SlotNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Slot not found")
    except PlanningFailed as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@admin_router.post("/weekly-schedule/duplicate", response_model=DuplicateWeekScheduleResult)
async def duplicate_weekly_schedule(
    payload: DuplicateWeekScheduleRequest,
    usecase: FromDishka[DuplicateWeekScheduleUseCase],
    _: UserBaseSchema = Depends(get_current_admin),
):
    return await usecase(payload.source_week_start, payload.target_week_start)
