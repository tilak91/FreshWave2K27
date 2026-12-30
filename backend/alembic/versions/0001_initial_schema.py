"""Initial schema for FreshWave 2026

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-30 13:20:00.000000
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "role IN ('ADMIN', 'REGISTRATION_OPERATOR', 'GATE_STAFF')",
            name="ck_users_valid_role",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_users_id", "users", ["id"])
    op.create_index("ix_users_username", "users", ["username"], unique=True)
    op.create_index("ix_users_role", "users", ["role"])
    op.create_index("ix_users_is_active", "users", ["is_active"])

    op.create_table(
        "event_settings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("event_name", sa.String(length=120), nullable=False),
        sa.Column("tagline", sa.String(length=200), nullable=False),
        sa.Column("event_date", sa.String(length=80), nullable=False),
        sa.Column("college_name", sa.String(length=150), nullable=False),
        sa.Column("venue", sa.String(length=200), nullable=False),
        sa.Column("pass_category", sa.String(length=64), nullable=False),
        sa.Column("registration_capacity", sa.Integer(), nullable=False),
        sa.Column("registration_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("branding_settings", sa.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("id = 1", name="ck_event_settings_singleton"),
        sa.CheckConstraint("registration_capacity >= 0", name="ck_event_settings_capacity_non_negative"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "students",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("student_uid", sa.String(length=32), nullable=False),
        sa.Column("full_name", sa.String(length=150), nullable=False),
        sa.Column("roll_number", sa.String(length=64), nullable=False),
        sa.Column("normalized_roll_number", sa.String(length=64), nullable=False),
        sa.Column("mobile_number", sa.String(length=20), nullable=False),
        sa.Column("branch", sa.String(length=80), nullable=False),
        sa.Column("academic_year", sa.String(length=32), nullable=False),
        sa.Column("created_by", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_students_id", "students", ["id"])
    op.create_index("ix_students_student_uid", "students", ["student_uid"], unique=True)
    op.create_index("ix_students_full_name", "students", ["full_name"])
    op.create_index("ix_students_normalized_roll_number", "students", ["normalized_roll_number"], unique=True)
    op.create_index("ix_students_branch", "students", ["branch"])
    op.create_index("ix_students_academic_year", "students", ["academic_year"])
    op.create_index("ix_students_created_by", "students", ["created_by"])
    op.create_index("ix_students_branch_year", "students", ["branch", "academic_year"])
    op.create_index("ix_students_created_at", "students", ["created_at"])

    op.create_table(
        "passes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("pass_id", sa.String(length=32), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("qr_token_hash", sa.String(length=128), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("checked_in_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("checked_in_by", sa.Integer(), nullable=True),
        sa.Column("check_in_method", sa.String(length=32), nullable=True),
        sa.Column("replaced_by_pass_id", sa.Integer(), nullable=True),
        sa.Column("revocation_reason", sa.String(length=255), nullable=True),
        sa.Column("created_by", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('ACTIVE', 'USED', 'REVOKED')", name="ck_passes_valid_status"),
        sa.CheckConstraint(
            "check_in_method IS NULL OR check_in_method IN ('QR_SCAN', 'MANUAL_ROLL_NUMBER')",
            name="ck_passes_valid_check_in_method",
        ),
        sa.ForeignKeyConstraint(["student_id"], ["students.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["checked_in_by"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["replaced_by_pass_id"], ["passes.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_passes_id", "passes", ["id"])
    op.create_index("ix_passes_pass_id", "passes", ["pass_id"], unique=True)
    op.create_index("ix_passes_student_id", "passes", ["student_id"])
    op.create_index("ix_passes_qr_token_hash", "passes", ["qr_token_hash"], unique=True)
    op.create_index("ix_passes_status", "passes", ["status"])
    op.create_index("ix_passes_checked_in_at", "passes", ["checked_in_at"])
    op.create_index("ix_passes_checked_in_by", "passes", ["checked_in_by"])
    op.create_index("ix_passes_check_in_method", "passes", ["check_in_method"])
    op.create_index("ix_passes_status_created", "passes", ["status", "created_at"])
    op.create_index(
        "uq_passes_one_active_per_student",
        "passes",
        ["student_id"],
        unique=True,
        postgresql_where=sa.text("status = 'ACTIVE'"),
        sqlite_where=sa.text("status = 'ACTIVE'"),
    )

    op.create_table(
        "entry_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("pass_id", sa.Integer(), nullable=True),
        sa.Column("student_id", sa.Integer(), nullable=True),
        sa.Column("gate_staff_id", sa.Integer(), nullable=False),
        sa.Column("scan_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("verification_method", sa.String(length=32), nullable=False),
        sa.Column("result", sa.String(length=32), nullable=False),
        sa.Column("queried_roll_number", sa.String(length=64), nullable=True),
        sa.Column("rejection_reason", sa.String(length=255), nullable=True),
        sa.Column("id_card_confirmed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.CheckConstraint(
            "verification_method IN ('QR_SCAN', 'MANUAL_ROLL_NUMBER')",
            name="ck_entry_logs_valid_method",
        ),
        sa.CheckConstraint(
            "result IN ('APPROVED', 'ALREADY_CHECKED_IN', 'REVOKED', 'INVALID_PASS', 'NOT_FOUND', 'REJECTED')",
            name="ck_entry_logs_valid_result",
        ),
        sa.ForeignKeyConstraint(["pass_id"], ["passes.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["student_id"], ["students.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["gate_staff_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_entry_logs_id", "entry_logs", ["id"])
    op.create_index("ix_entry_logs_pass_id", "entry_logs", ["pass_id"])
    op.create_index("ix_entry_logs_student_id", "entry_logs", ["student_id"])
    op.create_index("ix_entry_logs_gate_staff_id", "entry_logs", ["gate_staff_id"])
    op.create_index("ix_entry_logs_scan_time", "entry_logs", ["scan_time"])
    op.create_index("ix_entry_logs_verification_method", "entry_logs", ["verification_method"])
    op.create_index("ix_entry_logs_result", "entry_logs", ["result"])
    op.create_index("ix_entry_logs_queried_roll_number", "entry_logs", ["queried_roll_number"])
    op.create_index("ix_entry_logs_method_result", "entry_logs", ["verification_method", "result"])

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("actor_user_id", sa.Integer(), nullable=True),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column("entity_id", sa.String(length=64), nullable=True),
        sa.Column("details", sa.JSON(), nullable=False),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_audit_logs_id", "audit_logs", ["id"])
    op.create_index("ix_audit_logs_actor_user_id", "audit_logs", ["actor_user_id"])
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])
    op.create_index("ix_audit_logs_action_created", "audit_logs", ["action", "created_at"])
    op.create_index("ix_audit_logs_entity", "audit_logs", ["entity_type", "entity_id"])


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("entry_logs")
    op.drop_table("passes")
    op.drop_table("students")
    op.drop_table("event_settings")
    op.drop_table("users")
