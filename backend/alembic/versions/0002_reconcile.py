"""reconcile: imports, return records, sales, matches, suppliers, case subjects (S2, PR 2)

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-10

Replaces `gstr2b_snapshots` / `gstr2b_records`, which no code ever wrote. The upgrade refuses to
run if either holds a row. Enum CHECK values are frozen literals here, not imported.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002"
down_revision: Union[str, Sequence[str], None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

IMMUTABLE_TABLES = ("import_batches", "return_records", "sales_records", "matches")

ROLES_OLD = ("STAFF", "OWNER", "ACCOUNTANT")
ROLES_NEW = (*ROLES_OLD, "BOOKKEEPER", "FAMILY")
TYPES_OLD = (
    "VALUE_MISMATCH", "TAX_TYPE", "GSTIN_INVALID", "MISSING_FIELD", "DUPLICATE",
    "MISSING_IN_2B", "UNKNOWN_IN_2B", "TIMING", "SPLIT_MERGE", "CREDIT_NOTE_UNMATCHED",
)
TYPES_NEW = (*TYPES_OLD, "RATE_MISMATCH")
IMS_ACTIONS = ("NONE", "ACCEPT", "REJECT", "PENDING")


def _sql(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


def _in(column: str, enum_name: str, values: tuple[str, ...]) -> sa.CheckConstraint:
    return sa.CheckConstraint(_sql(column, values), name=f"ck_{column}_{enum_name}")


def _ts() -> sa.DateTime:
    return sa.DateTime(timezone=True)


def _money(name: str) -> sa.Column:
    return sa.Column(name, sa.Numeric(precision=18, scale=2), nullable=False)


def _replace_check(batch, name: str, column: str, values: tuple[str, ...]) -> None:
    batch.drop_constraint(name, type_="check")
    batch.create_check_constraint(name, _sql(column, values))


def upgrade() -> None:
    bind = op.get_bind()
    for table in ("gstr2b_records", "gstr2b_snapshots"):
        if bind.execute(sa.text(f"SELECT count(*) FROM {table}")).scalar_one():
            raise RuntimeError(f"{table} holds rows; 0002 would drop them. Nothing was changed.")

    with op.batch_alter_table("clients") as batch:
        batch.add_column(sa.Column("slug", sa.String(), nullable=True))
        batch.add_column(
            sa.Column("is_sample", sa.Boolean(), server_default=sa.false(), nullable=False)
        )
        batch.create_unique_constraint("uq_clients_slug", ["slug"])
    with op.batch_alter_table("users") as batch:
        batch.add_column(sa.Column("slug", sa.String(), nullable=True))
        batch.create_unique_constraint("uq_users_client_slug", ["client_id", "slug"])
        _replace_check(batch, "ck_role_role", "role", ROLES_NEW)
    with op.batch_alter_table("passports") as batch:
        batch.add_column(sa.Column("period", sa.String(), nullable=True))
        batch.add_column(sa.Column("subject_ref", sa.String(), nullable=True))
        batch.add_column(sa.Column("expected_by", sa.Date(), nullable=True))
        batch.create_unique_constraint("uq_passports_client_subject", ["client_id", "subject_ref"])
        _replace_check(batch, "ck_type_passporttype", "type", TYPES_NEW)

    op.drop_index(op.f("ix_gstr2b_records_snapshot_id"), table_name="gstr2b_records")
    op.drop_table("gstr2b_records")
    op.drop_index(op.f("ix_gstr2b_snapshots_client_id"), table_name="gstr2b_snapshots")
    op.drop_table("gstr2b_snapshots")

    op.create_table(
        "suppliers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("client_id", sa.Integer(), nullable=False),
        sa.Column("gstin", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("filing_frequency", sa.String(), nullable=False),
        _in("filing_frequency", "filingfrequency", ("MONTHLY", "QRMP", "UNKNOWN")),
        sa.ForeignKeyConstraint(["client_id"], ["clients.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("client_id", "gstin", name="uq_suppliers_client_gstin"),
    )
    op.create_index(op.f("ix_suppliers_client_id"), "suppliers", ["client_id"])
    op.create_table(
        "import_batches",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("client_id", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("period", sa.String(), nullable=False),
        sa.Column("as_of", sa.Date(), nullable=False),
        sa.Column("received_on", sa.Date(), nullable=False),
        sa.Column("received_by", sa.Integer(), nullable=True),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("original_filename", sa.String(), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("content", sa.LargeBinary(), nullable=False),
        sa.Column("badge", sa.String(), nullable=False),
        sa.Column("record_count", sa.Integer(), nullable=False),
        sa.Column("findings", sa.JSON(), nullable=False),
        sa.Column("imported_at", _ts(), nullable=False),
        sa.CheckConstraint("size <= 5242880", name="ck_import_batches_max_5mb"),
        _in("kind", "importkind", ("GSTR_2B", "IMS_2A_VIEW", "GSTR_1", "SALES_REGISTER")),
        _in("badge", "databadge", ("SAMPLE", "USER_UPLOADED")),
        sa.ForeignKeyConstraint(["client_id"], ["clients.id"]),
        sa.ForeignKeyConstraint(["received_by"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "client_id", "kind", "period", "sha256", name="uq_import_batches_same_file"
        ),
    )
    op.create_index(op.f("ix_import_batches_client_id"), "import_batches", ["client_id"])
    op.create_table(
        "return_records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("batch_id", sa.Integer(), nullable=False),
        sa.Column("section", sa.String(), nullable=False),
        sa.Column("supplier_gstin", sa.String(), nullable=False),
        sa.Column("trade_name", sa.String(), nullable=True),
        sa.Column("invoice_no", sa.String(), nullable=False),
        sa.Column("invoice_no_normalised", sa.String(), nullable=False),
        sa.Column("invoice_date", sa.Date(), nullable=False),
        _money("taxable"),
        _money("igst"),
        _money("cgst"),
        _money("sgst"),
        _money("cess"),
        sa.Column("ims_action", sa.String(), nullable=False),
        sa.Column("supplier_filed_on", sa.Date(), nullable=True),
        sa.Column("supplier_period", sa.String(), nullable=True),
        sa.Column("itc_available", sa.String(), nullable=True),
        _in("section", "returnsection", ("B2B", "CDNR")),
        _in("ims_action", "imsaction", IMS_ACTIONS),
        sa.ForeignKeyConstraint(["batch_id"], ["import_batches.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_return_records_batch_id"), "return_records", ["batch_id"])
    op.create_table(
        "sales_records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("batch_id", sa.Integer(), nullable=False),
        sa.Column("period", sa.String(), nullable=False),
        sa.Column("invoice_no", sa.String(), nullable=True),
        sa.Column("invoice_date", sa.Date(), nullable=True),
        sa.Column("buyer_gstin", sa.String(), nullable=True),
        sa.Column("place_of_supply", sa.String(), nullable=True),
        sa.Column("rate", sa.Numeric(precision=6, scale=2), nullable=True),
        _money("taxable"),
        _money("igst"),
        _money("cgst"),
        _money("sgst"),
        sa.ForeignKeyConstraint(["batch_id"], ["import_batches.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_sales_records_batch_id"), "sales_records", ["batch_id"])
    op.create_table(
        "matches",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("client_id", sa.Integer(), nullable=False),
        sa.Column("return_record_id", sa.Integer(), nullable=False),
        sa.Column("document_id", sa.Integer(), nullable=False),
        sa.Column("extraction_id", sa.Integer(), nullable=False),
        sa.Column("tier", sa.String(), nullable=False),
        sa.Column("keys", sa.JSON(), nullable=False),
        sa.Column("differences", sa.JSON(), nullable=False),
        sa.Column("timing_note", sa.String(), nullable=True),
        sa.Column("run_id", sa.String(), nullable=False),
        sa.Column("created_at", _ts(), nullable=False),
        _in("tier", "matchtier", ("EXACT", "NORMALISED", "CANDIDATE")),
        sa.ForeignKeyConstraint(["client_id"], ["clients.id"]),
        sa.ForeignKeyConstraint(["return_record_id"], ["return_records.id"]),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"]),
        sa.ForeignKeyConstraint(["extraction_id"], ["extractions.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_matches_client_id"), "matches", ["client_id"])
    op.create_index(op.f("ix_matches_return_record_id"), "matches", ["return_record_id"])
    op.create_index(op.f("ix_matches_document_id"), "matches", ["document_id"])

    if bind.dialect.name == "postgresql":
        for table in IMMUTABLE_TABLES:
            op.execute(
                f"CREATE TRIGGER {table}_immutable BEFORE UPDATE OR DELETE ON {table} "
                "FOR EACH ROW EXECUTE FUNCTION lg_reject_mutation()"
            )


def downgrade() -> None:
    """Drops the S2 tables and their rows, and recreates the two empty 0001 tables."""
    for table in ("matches", "sales_records", "return_records", "import_batches", "suppliers"):
        op.drop_table(table)  # indexes and triggers go with the table

    op.create_table(
        "gstr2b_snapshots",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("client_id", sa.Integer(), nullable=False),
        sa.Column("as_of", _ts(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("source_filename", sa.String(), nullable=False),
        sa.Column("imported_at", _ts(), nullable=False),
        sa.ForeignKeyConstraint(["client_id"], ["clients.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_gstr2b_snapshots_client_id"), "gstr2b_snapshots", ["client_id"])
    op.create_table(
        "gstr2b_records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("snapshot_id", sa.Integer(), nullable=False),
        sa.Column("supplier_gstin", sa.String(), nullable=False),
        sa.Column("invoice_no", sa.String(), nullable=False),
        sa.Column("invoice_no_normalised", sa.String(), nullable=False),
        sa.Column("invoice_date", sa.Date(), nullable=False),
        _money("taxable"),
        _money("igst"),
        _money("cgst"),
        _money("sgst"),
        sa.Column("ims_action", sa.String(), nullable=False),
        sa.Column("filing_period", sa.String(), nullable=True),
        _in("ims_action", "imsaction", IMS_ACTIONS),
        sa.ForeignKeyConstraint(["snapshot_id"], ["gstr2b_snapshots.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_gstr2b_records_snapshot_id"), "gstr2b_records", ["snapshot_id"])

    with op.batch_alter_table("passports") as batch:
        _replace_check(batch, "ck_type_passporttype", "type", TYPES_OLD)
        batch.drop_constraint("uq_passports_client_subject", type_="unique")
        batch.drop_column("expected_by")
        batch.drop_column("subject_ref")
        batch.drop_column("period")
    with op.batch_alter_table("users") as batch:
        _replace_check(batch, "ck_role_role", "role", ROLES_OLD)
        batch.drop_constraint("uq_users_client_slug", type_="unique")
        batch.drop_column("slug")
    with op.batch_alter_table("clients") as batch:
        batch.drop_constraint("uq_clients_slug", type_="unique")
        batch.drop_column("is_sample")
        batch.drop_column("slug")
