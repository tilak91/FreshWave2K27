"""Add student email, payment_mode, and soft-hide columns

Revision ID: 0002_email_payment_hidden
Revises: 0001_initial_schema
Create Date: 2026-12-30 14:48:00.000000
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_email_payment_hidden"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("students", schema=None) as batch_op:
        batch_op.add_column(sa.Column("email", sa.String(length=254), nullable=True))
        batch_op.add_column(
            sa.Column(
                "payment_mode",
                sa.String(length=16),
                nullable=False,
                server_default="Cash",
            )
        )
        batch_op.add_column(
            sa.Column(
                "is_hidden",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            )
        )
        batch_op.add_column(sa.Column("hidden_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.create_check_constraint(
            "ck_students_valid_payment_mode",
            "payment_mode IN ('Cash', 'Online')",
        )
        batch_op.create_index("ix_students_email", ["email"], unique=False)
        batch_op.create_index("ix_students_is_hidden", ["is_hidden"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("students", schema=None) as batch_op:
        batch_op.drop_index("ix_students_is_hidden")
        batch_op.drop_index("ix_students_email")
        batch_op.drop_constraint("ck_students_valid_payment_mode", type_="check")
        batch_op.drop_column("hidden_at")
        batch_op.drop_column("is_hidden")
        batch_op.drop_column("payment_mode")
        batch_op.drop_column("email")

