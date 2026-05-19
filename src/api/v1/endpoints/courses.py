from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, HTTPException
from starlette import status

from src.application.ports.services.catalog_tc import CatalogServicePort
from src.application.schemas.catalog import CourseRead, CourseShortRead


courses_router = APIRouter(prefix="/courses", tags=["courses"], route_class=DishkaRoute)


@courses_router.get("/", response_model=list[CourseShortRead])
async def list_courses(catalog_service: FromDishka[CatalogServicePort]):
    return await catalog_service.list_courses(active_only=True)


@courses_router.get("/{course_id}", response_model=CourseRead)
async def get_course(course_id: int, catalog_service: FromDishka[CatalogServicePort]):
    course = await catalog_service.get_course(course_id)
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")
    return course
