from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.core.exceptions.training_center import TrainerNotFound
from src.application.ports.repositories.trainer_tc import TrainerRepositoryPort
from src.application.schemas.trainer import TrainerCreate, TrainerRead, TrainerUpdate
from src.infrastructure.database.models import Employee, Position, Trainer, User


class TrainerRepository(TrainerRepositoryPort):
    def __init__(self, session: AsyncSession):
        self._session = session

    async def create(self, data: TrainerCreate) -> TrainerRead:
        obj = Trainer(id=data.user_id, bio=data.bio, experience_years=data.experience_years)
        self._session.add(obj)
        await self._session.flush()
        return await self.get(data.user_id)

    async def get(self, trainer_id: int) -> TrainerRead | None:
        stmt = (
            select(Trainer, User.first_name, User.last_name, User.middle_name, Position.name)
            .join(User, Trainer.id == User.id)
            .outerjoin(Employee, Employee.id == Trainer.id)
            .outerjoin(Position, Position.id == Employee.position_id)
            .where(Trainer.id == trainer_id)
        )
        row = (await self._session.execute(stmt)).first()
        if row is None:
            return None
        trainer, first_name, last_name, middle_name, position_name = row
        return TrainerRead(
            id=trainer.id,
            first_name=first_name,
            last_name=last_name,
            middle_name=middle_name,
            bio=trainer.bio,
            image=trainer.image,
            experience_years=trainer.experience_years,
            position_name=position_name,
        )

    async def list(self) -> list[TrainerRead]:
        stmt = (select(Trainer, User.first_name, User.last_name, User.middle_name, Position.name)
            .join(User, Trainer.id == User.id)
            .outerjoin(Employee, Employee.id == Trainer.id)
            .outerjoin(Position, Position.id == Employee.position_id)
            .order_by(User.last_name, User.first_name))
        result = await self._session.execute(stmt)
        return [
            TrainerRead(
                id=trainer.id,
                first_name=first_name,
                last_name=last_name,
                middle_name=middle_name,
                bio=trainer.bio,
                image=trainer.image,
                experience_years=trainer.experience_years,
                position_name=position_name,
            )
            for trainer, first_name, last_name, middle_name, position_name in result.all()
        ]

    async def update(self, trainer_id: int, data: TrainerUpdate) -> None:
        payload = data.model_dump(exclude_unset=True)
        stmt = update(Trainer).where(Trainer.id == trainer_id).values(**payload)
        result = await self._session.execute(stmt)
        if result.rowcount == 0:
            raise TrainerNotFound
