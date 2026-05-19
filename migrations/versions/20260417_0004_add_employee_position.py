"""add employee and position tables

Revision ID: 20260417_0004
Revises: 20260413_0003
Create Date: 2026-04-17 17:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260417_0004"
down_revision = "20260413_0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "position",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_position_name", "position", ["name"], unique=True)

    op.create_table(
        "employee",
        sa.Column("id", sa.Integer(), sa.ForeignKey("user.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("position_id", sa.Integer(), sa.ForeignKey("position.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("personnel_no", sa.String(length=64), nullable=True),
        sa.Column("hired_at", sa.Date(), nullable=True),
        sa.Column("fired_at", sa.Date(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_employee_position_id", "employee", ["position_id"], unique=False)
    op.create_index("ix_employee_personnel_no", "employee", ["personnel_no"], unique=True)

    op.execute(
        sa.text(
            """
            INSERT INTO position (name, description, is_active)
            VALUES ('trainer', 'Default trainer position', true)
            ON CONFLICT (name) DO NOTHING
            """
        )
    )


def downgrade() -> None:
    op.drop_index("ix_employee_personnel_no", table_name="employee")
    op.drop_index("ix_employee_position_id", table_name="employee")
    op.drop_table("employee")
    op.drop_index("ix_position_name", table_name="position")
    op.drop_table("position")
