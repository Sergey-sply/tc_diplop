from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.infrastructure.database.models.base import Base


class Trainer(Base):
    __tablename__ = "trainer"

    id: Mapped[int] = mapped_column(Integer, ForeignKey("user.id", ondelete="CASCADE"), primary_key=True)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    image: Mapped[str | None] = mapped_column(String, nullable=True)
    experience_years: Mapped[int] = mapped_column(Integer, default=0)
    created: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user: Mapped["User"] = relationship("User", back_populates="trainer", uselist=False)
    employee: Mapped["Employee"] = relationship(
        "Employee",
        back_populates="trainer",
        uselist=False,
        primaryjoin="foreign(Trainer.id) == Employee.id",
    )
    slot_templates: Mapped[list["SlotTemplate"]] = relationship("SlotTemplate", back_populates="trainer", uselist=True)
    slots: Mapped[list["TrainingSlot"]] = relationship("TrainingSlot", back_populates="trainer", uselist=True)
    normative_attempts: Mapped[list["NormativeAttempt"]] = relationship(
        "NormativeAttempt",
        back_populates="trainer",
        uselist=True,
    )
