"""figures and sample business: received_on, shared originals, display fields, CA flags (S2, PR 3)

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-10

Enum CHECK values are frozen literals here, not imported.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0003"
down_revision: Union[str, Sequence[str], None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

BACKENDS_OLD = "storage_backend IN ('POSTGRES')"
BACKENDS_NEW = "storage_backend IN ('POSTGRES', 'SHARED')"
BACKEND_CHECK = "ck_storage_backend_storagebackend"

NEW_COLUMNS = {
    "clients": (
        ("town", sa.String()),
        ("state_name", sa.String()),
        ("scheme", sa.String()),
        ("sample_of", sa.String()),
        ("copy_no", sa.Integer()),
        ("retired_at", sa.DateTime(timezone=True)),
    ),
    "users": (("lang", sa.String()),),
    "suppliers": (
        ("slug", sa.String()),
        ("city", sa.String()),
        ("state", sa.String()),
        ("lang", sa.String()),
        ("wa_number", sa.String()),
    ),
    "documents": (
        ("received_on", sa.Date()),
        ("external_ref", sa.String()),
        ("badge", sa.String()),
        ("source", sa.String()),
    ),
    "import_batches": (("external_ref", sa.String()),),
    "passports": (("external_ref", sa.String()),),
}


def upgrade() -> None:
    for table, columns in NEW_COLUMNS.items():
        with op.batch_alter_table(table) as batch:
            for name, kind in columns:
                batch.add_column(sa.Column(name, kind, nullable=True))
            if table == "documents":
                batch.drop_constraint(BACKEND_CHECK, type_="check")
                batch.create_check_constraint(BACKEND_CHECK, BACKENDS_NEW)
            if table == "import_batches":  # null when the bytes are a shared original
                batch.alter_column("content", existing_type=sa.LargeBinary(), nullable=True)

    op.create_table(
        "originals",
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("content", sa.LargeBinary(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("size <= 5242880", name="ck_originals_max_5mb"),
        sa.PrimaryKeyConstraint("sha256"),
    )
    op.create_table(
        "ca_flags",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("client_id", sa.Integer(), nullable=False),
        sa.Column("external_ref", sa.String(), nullable=False),
        sa.Column("period", sa.String(), nullable=False),
        sa.Column("document_id", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("detail", sa.String(), nullable=False),
        sa.Column("amount", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("rule_ref", sa.String(), nullable=False),
        sa.Column("options", sa.JSON(), nullable=False),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("raised_on", sa.Date(), nullable=False),
        sa.Column("raised_by", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["client_id"], ["clients.id"]),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"]),
        sa.ForeignKeyConstraint(["raised_by"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("client_id", "external_ref", name="uq_ca_flags_client_ref"),
    )
    op.create_index(op.f("ix_ca_flags_client_id"), "ca_flags", ["client_id"])

    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "CREATE TRIGGER originals_immutable BEFORE UPDATE OR DELETE ON originals "
            "FOR EACH ROW EXECUTE FUNCTION lg_reject_mutation()"
        )


def downgrade() -> None:
    """Refuses if any row depends on a shared original: its bytes would be lost."""
    bind = op.get_bind()
    if bind.execute(sa.text("SELECT count(*) FROM originals")).scalar_one():
        raise RuntimeError("originals holds rows; downgrading would lose stored files.")
    op.drop_table("ca_flags")
    op.drop_table("originals")
    for table, columns in NEW_COLUMNS.items():
        with op.batch_alter_table(table) as batch:
            if table == "documents":
                batch.drop_constraint(BACKEND_CHECK, type_="check")
                batch.create_check_constraint(BACKEND_CHECK, BACKENDS_OLD)
            if table == "import_batches":
                batch.alter_column("content", existing_type=sa.LargeBinary(), nullable=False)
            for name, _ in columns:
                batch.drop_column(name)
