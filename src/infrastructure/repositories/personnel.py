from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.ports.repositories.personnel import EmployeeRepositoryPort, PositionRepositoryPort
from src.application.schemas.personnel import EmployeeCreate, EmployeeRead, EmployeeUpdate, PositionCreate, PositionRead, PositionUpdate
from src.infrastructure.database.models import Employee, Position, Trainer, User


class PositionRepository(PositionRepositoryPort):
    def __init__(self, session: AsyncSession):
        self._session = session

    async def create(self, data: PositionCreate) -> PositionRead:
        obj = Position(**data.model_dump())
        self._session.add(obj)
        await self._session.flush()
        return PositionRead(id=obj.id, name=obj.name, description=obj.description, is_active=obj.is_active)

    async def list(self) -> list[PositionRead]:
        result = await self._session.execute(select(Position).order_by(Position.name))
        return [
            PositionRead(id=row.id, name=row.name, description=row.description, is_active=row.is_active)
            for row in result.scalars().all()
        ]

    async def get_by_name(self, name: str) -> PositionRead | None:
        row = (await self._session.execute(select(Position).where(Position.name == name))).scalar_one_or_none()
        if row is None:
            return None
        return PositionRead(id=row.id, name=row.name, description=row.description, is_active=row.is_active)

    async def update(self, position_id: int, data: PositionUpdate) -> PositionRead | None:
        payload = data.model_dump(exclude_unset=True)
        if payload:
            await self._session.execute(update(Position).where(Position.id == position_id).values(**payload))
            await self._session.flush()
        row = (await self._session.execute(select(Position).where(Position.id == position_id))).scalar_one_or_none()
        if row is None:
            return None
        return PositionRead(id=row.id, name=row.name, description=row.description, is_active=row.is_active)


class EmployeeRepository(EmployeeRepositoryPort):
    def __init__(self, session: AsyncSession):
        self._session = session

    async def create(self, data: EmployeeCreate) -> EmployeeRead:
        obj = Employee(
            id=data.user_id,
            position_id=data.position_id,
            personnel_no=data.personnel_no,
            hired_at=data.hired_at,
            fired_at=data.fired_at,
            is_active=data.is_active,
        )
        self._session.add(obj)
        await self._session.flush()
        return await self.get(data.user_id)

    async def get(self, user_id: int) -> EmployeeRead | None:
        stmt = (
            select(Employee, User, Position.name, Trainer.id)
            .join(User, Employee.id == User.id)
            .join(Position, Employee.position_id == Position.id)
            .outerjoin(Trainer, Trainer.id == Employee.id)
            .where(Employee.id == user_id)
        )
        row = (await self._session.execute(stmt)).first()
        if row is None:
            return None
        employee, user, position_name, trainer_id = row
        return EmployeeRead(
            id=employee.id,
            first_name=user.first_name,
            last_name=user.last_name,
            middle_name=user.middle_name,
            email=user.email,
            position_id=employee.position_id,
            position_name=position_name,
            personnel_no=employee.personnel_no,
            hired_at=employee.hired_at,
            fired_at=employee.fired_at,
            is_active=employee.is_active,
            created=employee.created,
            updated=employee.updated,
            is_trainer=trainer_id is not None,
        )

    async def list(self) -> list[EmployeeRead]:
        stmt = (
            select(Employee, User, Position.name, Trainer.id)
            .join(User, Employee.id == User.id)
            .join(Position, Employee.position_id == Position.id)
            .outerjoin(Trainer, Trainer.id == Employee.id)
            .order_by(User.last_name, User.first_name)
        )
        rows = (await self._session.execute(stmt)).all()
        return [
            EmployeeRead(
                id=employee.id,
                first_name=user.first_name,
                last_name=user.last_name,
                middle_name=user.middle_name,
                email=user.email,
                position_id=employee.position_id,
                position_name=position_name,
                personnel_no=employee.personnel_no,
                hired_at=employee.hired_at,
                fired_at=employee.fired_at,
                is_active=employee.is_active,
                created=employee.created,
                updated=employee.updated,
                is_trainer=trainer_id is not None,
            )
            for employee, user, position_name, trainer_id in rows
        ]

    async def update(self, user_id: int, data: EmployeeUpdate) -> EmployeeRead | None:
        payload = data.model_dump(exclude_unset=True)
        if payload:
            await self._session.execute(update(Employee).where(Employee.id == user_id).values(**payload))
            await self._session.flush()
        return await self.get(user_id)

    async def ensure_for_position(self, user_id: int, position_name: str) -> EmployeeRead:
        existing = await self.get(user_id)
        position = (await self._session.execute(select(Position).where(Position.name == position_name))).scalar_one_or_none()
        if position is None:
            position = Position(name=position_name, description=f"Auto-created position: {position_name}", is_active=True)
            self._session.add(position)
            await self._session.flush()

        if existing is not None:
            await self._session.execute(
                update(Employee).where(Employee.id == user_id).values(position_id=position.id, is_active=True)
            )
            await self._session.flush()
            refreshed = await self.get(user_id)
            assert refreshed is not None
            return refreshed

        obj = Employee(id=user_id, position_id=position.id, is_active=True)
        self._session.add(obj)
        await self._session.flush()
        created = await self.get(user_id)
        assert created is not None
        return created
