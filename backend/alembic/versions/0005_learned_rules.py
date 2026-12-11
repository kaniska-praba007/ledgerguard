"""learned rules, append-only: one row per version of a rule (S2, PR 6)

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-11

Enum CHECK values are frozen literals here, not imported.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0005"
down_revision: Union[str, Sequence[str], None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

STATUSES = "status IN ('proposed', 'active', 'declined', 'awaiting_ca')"


def upgrade() -> None:
    op.create_table(
        "learned_rules",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("client_id", sa.Integer(), nullable=False),
        sa.Column("rule_key", sa.String(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("supersedes", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("scope", sa.String(), nullable=False),
        sa.Column("effect", sa.String(), nullable=False),
        sa.Column("pattern", sa.JSON(), nullable=False),
        sa.Column("changes_tax_outcome", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("effective_on", sa.Date(), nullable=False),
        sa.Column("proposed_on", sa.Date(), nullable=False),
        sa.Column("proposed_from", sa.String(), nullable=False),
        sa.Column("decision_id", sa.String(), nullable=False),
        sa.Column("accepted_by", sa.Integer(), nullable=True),
        sa.Column("accepted_on", sa.Date(), nullable=True),
        sa.Column("accepted_time", sa.String(), nullable=True),
        sa.Column("ca_approved_by", sa.Integer(), nullable=True),
        sa.Column("ca_approved_on", sa.Date(), nullable=True),
        sa.Column("ca_approved_time", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(STATUSES, name="ck_status_learnedrulestatus"),
        sa.CheckConstraint(
            "status <> 'active' OR (accepted_by IS NOT NULL AND accepted_on IS NOT NULL)",
            name="ck_learned_rules_active_has_user_date",
        ),
        sa.ForeignKeyConstraint(["client_id"], ["clients.id"]),
        sa.ForeignKeyConstraint(["accepted_by"], ["users.id"]),
        sa.ForeignKeyConstraint(["ca_approved_by"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("client_id", "rule_key", "version", name="uq_learned_rules_version"),
    )
    op.create_index(op.f("ix_learned_rules_client_id"), "learned_rules", ["client_id"])
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "CREATE TRIGGER learned_rules_immutable BEFORE UPDATE OR DELETE ON learned_rules "
            "FOR EACH ROW EXECUTE FUNCTION lg_reject_mutation()"
        )


def downgrade() -> None:
    """Refuses if the table holds rows: they record what people agreed to."""
    if op.get_bind().execute(sa.text("SELECT count(*) FROM learned_rules")).scalar_one():
        raise RuntimeError("learned_rules holds rows; downgrading would lose the record.")
    op.drop_table("learned_rules")
