from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.infrastructure.database.models.base import Base


class TrainingActivity(Base):
    __tablename__ = "training_activity"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    max_group_size: Mapped[int] = mapped_column(Integer, nullable=False)
    is_assessment: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    course_steps: Mapped[list["CourseStep"]] = relationship("CourseStep", back_populates="activity", uselist=True)
    slot_templates: Mapped[list["SlotTemplate"]] = relationship("SlotTemplate", back_populates="activity", uselist=True)
    slots: Mapped[list["TrainingSlot"]] = relationship("TrainingSlot", back_populates="activity", uselist=True)


class NormativeDefinition(Base):
    __tablename__ = "normative_definition"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    unit: Mapped[str | None] = mapped_column(String(32), nullable=True)
    value_type: Mapped[str] = mapped_column(String(32), nullable=False, default="number")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    better_high: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    results: Mapped[list["NormativeAttemptResult"]] = relationship(
        "NormativeAttemptResult",
        back_populates="normative",
        uselist=True,
    )


class Course(Base):
    __tablename__ = "course"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False)
    min_rest_days: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    max_gap_days: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    steps: Mapped[list["CourseStep"]] = relationship(
        "CourseStep",
        back_populates="course",
        uselist=True,
        cascade="all, delete-orphan",
        order_by="CourseStep.sequence_no",
    )
    enrollments: Mapped[list["CourseEnrollment"]] = relationship("CourseEnrollment", back_populates="course", uselist=True)


class CourseStep(Base):
    __tablename__ = "course_step"
    __table_args__ = (UniqueConstraint("course_id", "sequence_no", name="uq_course_step_course_seq"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(Integer, ForeignKey("course.id", ondelete="CASCADE"), nullable=False)
    activity_id: Mapped[int] = mapped_column(Integer, ForeignKey("training_activity.id", ondelete="RESTRICT"), nullable=False)
    sequence_no: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str | None] = mapped_column(String(128), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    course: Mapped["Course"] = relationship("Course", back_populates="steps", uselist=False)
    activity: Mapped["TrainingActivity"] = relationship("TrainingActivity", back_populates="course_steps", uselist=False)
    plan_items: Mapped[list["EnrollmentPlanItem"]] = relationship("EnrollmentPlanItem", back_populates="course_step", uselist=True)
