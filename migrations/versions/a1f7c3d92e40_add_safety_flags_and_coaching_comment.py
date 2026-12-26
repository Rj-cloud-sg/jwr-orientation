"""add safety flags and coaching comment

Revision ID: a1f7c3d92e40
Revises: c00c527f8729
Create Date: 2026-12-26 18:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a1f7c3d92e40"
down_revision: Union[str, Sequence[str], None] = "c00c527f8729"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "safety_flags",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("learner_id", sa.Integer(), nullable=False),
        sa.Column("attempt_id", sa.Integer(), nullable=False),
        sa.Column("question_id", sa.String(length=64), nullable=False),
        sa.Column("description", sa.String(length=400), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("reviewed_by", sa.Integer(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["attempt_id"], ["attempts.id"]),
        sa.ForeignKeyConstraint(["learner_id"], ["learners.id"]),
        sa.ForeignKeyConstraint(["reviewed_by"], ["hr_users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_safety_flags_learner_id"), "safety_flags", ["learner_id"], unique=False)
    # Nullable, because coaching decisions made before this have no comment.
    op.add_column("signoff_events", sa.Column("comment", sa.String(length=400), nullable=True))


def downgrade() -> None:
    op.drop_column("signoff_events", "comment")
    op.drop_index(op.f("ix_safety_flags_learner_id"), table_name="safety_flags")
    op.drop_table("safety_flags")
