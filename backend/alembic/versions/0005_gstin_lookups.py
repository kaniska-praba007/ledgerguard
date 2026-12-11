"""gstin_lookups: cached GSTIN provider answers and who agreed to each live one (S2, PR 9a)

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-11

Not append-only: the rows are the business's own data and are deleted with it.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0005"
down_revision: Union[str, Sequence[str], None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "gstin_lookups",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("client_id", sa.Integer(), nullable=False),
        sa.Column("gstin", sa.String(), nullable=False),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("subject", sa.String(), nullable=False),
        sa.Column("outcome", sa.String(), nullable=False),
        sa.Column("legal_name", sa.String(), nullable=True),
        sa.Column("trade_name", sa.String(), nullable=True),
        sa.Column("state_name", sa.String(), nullable=True),
        sa.Column("registration_status", sa.String(), nullable=True),
        sa.Column("requested_by", sa.Integer(), nullable=False),
        sa.Column("consent_id", sa.String(), nullable=True),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("source IN ('live', 'test')", name="ck_gstin_lookups_source"),
        sa.CheckConstraint(
            "outcome IN ('found', 'not_found', 'failed')", name="ck_gstin_lookups_outcome"
        ),
        sa.CheckConstraint(
            "source <> 'live' OR consent_id IS NOT NULL", name="ck_gstin_lookups_live_consent"
        ),
        sa.ForeignKeyConstraint(["client_id"], ["clients.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["requested_by"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_gstin_lookups_client_id"), "gstin_lookups", ["client_id"])
    op.create_index(op.f("ix_gstin_lookups_checked_at"), "gstin_lookups", ["checked_at"])


def downgrade() -> None:
    op.drop_table("gstin_lookups")
