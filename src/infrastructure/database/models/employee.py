from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.infrastructure.database.models.base import Base


class Employee(Base):
    __tablename__ = "employee"

    id: Mapped[int] = mapped_column(Integer, ForeignKey("user.id", ondelete="CASCADE"), primary_key=True)
    position_id: Mapped[int] = mapped_column(Integer, ForeignKey("position.id", ondelete="RESTRICT"), nullable=False, index=True)
    personnel_no: Mapped[str | None] = mapped_column(String(64), nullable=True, unique=True)
    hired_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    fired_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user: Mapped["User"] = relationship("User", back_populates="employee", uselist=False)
    position: Mapped["Position"] = relationship("Position", back_populates="employees", uselist=False)
    trainer: Mapped["Trainer"] = relationship(
        "Trainer",
        back_populates="employee",
        uselist=False,
        primaryjoin="Employee.id == foreign(Trainer.id)",
    )
