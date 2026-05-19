from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.infrastructure.database.models.base import Base


class CourseEnrollment(Base):
    __tablename__ = "course_enrollment"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    client_id: Mapped[int] = mapped_column(Integer, ForeignKey("client.id", ondelete="CASCADE"), nullable=False)
    course_id: Mapped[int] = mapped_column(Integer, ForeignKey("course.id", ondelete="RESTRICT"), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    created: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    client: Mapped["Client"] = relationship("Client", back_populates="enrollments", uselist=False)
    course: Mapped["Course"] = relationship("Course", back_populates="enrollments", uselist=False)
    plan_items: Mapped[list["EnrollmentPlanItem"]] = relationship(
        "EnrollmentPlanItem",
        back_populates="enrollment",
        uselist=True,
        cascade="all, delete-orphan",
        order_by="EnrollmentPlanItem.sequence_no",
    )


class EnrollmentPlanItem(Base):
    __tablename__ = "enrollment_plan_item"
    __table_args__ = (UniqueConstraint("enrollment_id", "sequence_no", name="uq_plan_item_enrollment_seq"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    enrollment_id: Mapped[int] = mapped_column(Integer, ForeignKey("course_enrollment.id", ondelete="CASCADE"), nullable=False)
    course_step_id: Mapped[int] = mapped_column(Integer, ForeignKey("course_step.id", ondelete="RESTRICT"), nullable=False)
    training_slot_id: Mapped[int] = mapped_column(Integer, ForeignKey("training_slot.id", ondelete="RESTRICT"), nullable=False)
    activity_id: Mapped[int] = mapped_column(Integer, ForeignKey("training_activity.id", ondelete="RESTRICT"), nullable=False)
    sequence_no: Mapped[int] = mapped_column(Integer, nullable=False)
    planned_starts_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    planned_ends_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    attendance_status: Mapped[str] = mapped_column(String(32), nullable=False, default="scheduled")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    trainer_marked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    enrollment: Mapped["CourseEnrollment"] = relationship("CourseEnrollment", back_populates="plan_items", uselist=False)
    course_step: Mapped["CourseStep"] = relationship("CourseStep", back_populates="plan_items", uselist=False)
    training_slot: Mapped["TrainingSlot"] = relationship("TrainingSlot", back_populates="plan_items", uselist=False)
    normative_attempt: Mapped["NormativeAttempt"] = relationship(
        "NormativeAttempt",
        back_populates="plan_item",
        uselist=False,
        cascade="all, delete-orphan",
    )


class NormativeAttempt(Base):
    __tablename__ = "normative_attempt"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plan_item_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("enrollment_plan_item.id", ondelete="CASCADE"), nullable=True)
    enrollment_id: Mapped[int] = mapped_column(Integer, ForeignKey("course_enrollment.id", ondelete="CASCADE"), nullable=False)
    client_id: Mapped[int] = mapped_column(Integer, ForeignKey("client.id", ondelete="CASCADE"), nullable=False)
    trainer_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("trainer.id", ondelete="SET NULL"), nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    plan_item: Mapped["EnrollmentPlanItem | None"] = relationship("EnrollmentPlanItem", back_populates="normative_attempt", uselist=False)
    trainer: Mapped["Trainer"] = relationship("Trainer", back_populates="normative_attempts", uselist=False)
    results: Mapped[list["NormativeAttemptResult"]] = relationship(
        "NormativeAttemptResult",
        back_populates="attempt",
        uselist=True,
        cascade="all, delete-orphan",
    )


class NormativeAttemptResult(Base):
    __tablename__ = "normative_attempt_result"
    __table_args__ = (UniqueConstraint("attempt_id", "normative_id", name="uq_attempt_normative"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    attempt_id: Mapped[int] = mapped_column(Integer, ForeignKey("normative_attempt.id", ondelete="CASCADE"), nullable=False)
    normative_id: Mapped[int] = mapped_column(Integer, ForeignKey("normative_definition.id", ondelete="RESTRICT"), nullable=False)
    numeric_value: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    text_value: Mapped[str | None] = mapped_column(String(255), nullable=True)
    passed: Mapped[bool | None] = mapped_column(nullable=True)

    attempt: Mapped["NormativeAttempt"] = relationship("NormativeAttempt", back_populates="results", uselist=False)
    normative: Mapped["NormativeDefinition"] = relationship("NormativeDefinition", back_populates="results", uselist=False)
