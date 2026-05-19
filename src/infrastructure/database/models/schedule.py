from datetime import date, datetime, time

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Time, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.infrastructure.database.models.base import Base


class SlotTemplate(Base):
    __tablename__ = "slot_template"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    activity_id: Mapped[int] = mapped_column(Integer, ForeignKey("training_activity.id", ondelete="CASCADE"), nullable=False)
    trainer_id: Mapped[int] = mapped_column(Integer, ForeignKey("trainer.id", ondelete="CASCADE"), nullable=False)
    weekday: Mapped[int] = mapped_column(Integer, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    capacity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    valid_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    valid_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    activity: Mapped["TrainingActivity"] = relationship("TrainingActivity", back_populates="slot_templates", uselist=False)
    trainer: Mapped["Trainer"] = relationship("Trainer", back_populates="slot_templates", uselist=False)
    slots: Mapped[list["TrainingSlot"]] = relationship("TrainingSlot", back_populates="slot_template", uselist=True)


class TrainingSlot(Base):
    __tablename__ = "training_slot"
    __table_args__ = (UniqueConstraint("slot_template_id", "starts_at", name="uq_training_slot_template_start"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slot_template_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("slot_template.id", ondelete="SET NULL"), nullable=True)
    activity_id: Mapped[int] = mapped_column(Integer, ForeignKey("training_activity.id", ondelete="RESTRICT"), nullable=False)
    trainer_id: Mapped[int] = mapped_column(Integer, ForeignKey("trainer.id", ondelete="RESTRICT"), nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    ends_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    current_load: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="open")
    created: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    slot_template: Mapped["SlotTemplate"] = relationship("SlotTemplate", back_populates="slots", uselist=False)
    activity: Mapped["TrainingActivity"] = relationship("TrainingActivity", back_populates="slots", uselist=False)
    trainer: Mapped["Trainer"] = relationship("Trainer", back_populates="slots", uselist=False)
    plan_items: Mapped[list["EnrollmentPlanItem"]] = relationship("EnrollmentPlanItem", back_populates="training_slot", uselist=True)
