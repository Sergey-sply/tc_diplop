from src.application.ports.repositories.catalog_tc import CatalogRepositoryPort
from src.application.ports.services.catalog_tc import CatalogServicePort
from src.application.schemas.catalog import ActivityCreate, ActivityRead, CourseCreate, CourseRead, CourseShortRead, NormativeCreate, NormativeRead


class CatalogService(CatalogServicePort):
    def __init__(self, repo: CatalogRepositoryPort):
        self.repo = repo

    async def create_activity(self, data: ActivityCreate) -> ActivityRead:
        return await self.repo.create_activity(data)

    async def list_activities(self) -> list[ActivityRead]:
        return await self.repo.list_activities()

    async def create_normative(self, data: NormativeCreate) -> NormativeRead:
        return await self.repo.create_normative(data)

    async def list_normatives(self) -> list[NormativeRead]:
        return await self.repo.list_normatives()

    async def create_course(self, data: CourseCreate) -> CourseRead:
        return await self.repo.create_course(data)

    async def get_course(self, course_id: int) -> CourseRead | None:
        return await self.repo.get_course(course_id)

    async def list_courses(self, active_only: bool = True) -> list[CourseShortRead]:
        return await self.repo.list_courses(active_only=active_only)
