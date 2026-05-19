"""decouple normative definitions from course steps

Revision ID: 20260411_0002
Revises: 20260411_0001
Create Date: 2026-04-11 18:45:00.000000

This migration reflects the updated domain model:
- a course step may simply be an assessment session like "Сдача нормативов"
- concrete normative definitions are NOT attached to the course step anymore
- a trainer records normative results separately by client after the session
- normative attempts are linked to enrollment, while plan_item becomes optional
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '20260411_0002'
down_revision: Union[str, Sequence[str], None] = '20260411_0001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1) remove normative bindings from course steps
    op.drop_table('course_step_normative')

    # 2) normative attempts should belong to an enrollment and may optionally
    #    point to a concrete plan item if backend auto-links them later.
    op.add_column('normative_attempt', sa.Column('enrollment_id', sa.Integer(), nullable=True))
    op.create_foreign_key(
        'fk_normative_attempt_enrollment',
        'normative_attempt',
        'course_enrollment',
        ['enrollment_id'],
        ['id'],
        ondelete='CASCADE',
    )

    # backfill enrollment_id from old mandatory plan_item link
    op.execute(
        """
        UPDATE normative_attempt AS na
        SET enrollment_id = epi.enrollment_id
        FROM enrollment_plan_item AS epi
        WHERE na.plan_item_id = epi.id
        """
    )

    op.alter_column('normative_attempt', 'enrollment_id', nullable=False)

    # drop old unique constraint: now there may be multiple attempts during the course
    op.drop_constraint('normative_attempt_plan_item_id_key', 'normative_attempt', type_='unique')
    op.alter_column('normative_attempt', 'plan_item_id', nullable=True)


def downgrade() -> None:
    op.alter_column('normative_attempt', 'plan_item_id', nullable=False)
    op.create_unique_constraint('normative_attempt_plan_item_id_key', 'normative_attempt', ['plan_item_id'])
    op.drop_constraint('fk_normative_attempt_enrollment', 'normative_attempt', type_='foreignkey')
    op.drop_column('normative_attempt', 'enrollment_id')

    op.create_table(
        'course_step_normative',
        sa.Column('step_id', sa.Integer(), nullable=False),
        sa.Column('normative_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['normative_id'], ['normative_definition.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['step_id'], ['course_step.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('step_id', 'normative_id'),
    )
