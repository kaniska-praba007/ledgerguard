"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-12-06 11:21:26.929355

Enum CHECKs are built from app.db.enums (single source of truth). Once this revision is
released, later revisions must freeze literal value lists instead of importing the enums.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from app.db import enums as e


# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

IMMUTABLE_TABLES = ("documents", "document_fingerprints", "extractions", "decision_cards", "audit_events")


def _in(column: str, enum: type, *, nullable: bool = False) -> sa.CheckConstraint:
    return sa.CheckConstraint(
        e.check_sql(column, enum, nullable=nullable), name=e.check_name(column, enum)
    )


def _ts() -> sa.DateTime:
    return sa.DateTime(timezone=True)


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "clients",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("gstin", sa.String(), nullable=True),
        sa.Column("state_code", sa.String(), nullable=True),
        sa.Column("default_filing_frequency", sa.String(), nullable=False),
        _in("default_filing_frequency", e.FilingFrequency),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("client_id", sa.Integer(), nullable=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("email", sa.String(), nullable=True),
        sa.Column("role", sa.String(), nullable=False),
        _in("role", e.Role),
        sa.ForeignKeyConstraint(["client_id"], ["clients.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_users_client_id"), "users", ["client_id"], unique=False)
    op.create_table(
        "audit_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("chain_id", sa.String(), nullable=False),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("client_id", sa.Integer(), nullable=False),
        sa.Column("event_type", sa.String(), nullable=False),
        sa.Column("actor_type", sa.String(), nullable=False),
        sa.Column("actor_id", sa.String(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("prev_hash", sa.String(), nullable=False),
        sa.Column("hash", sa.String(), nullable=False),
        sa.Column("created_at", _ts(), nullable=False),
        _in("actor_type", e.ActorType),
        sa.ForeignKeyConstraint(["client_id"], ["clients.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("chain_id", "seq", name="uq_audit_chain_seq"),
    )
    op.create_index(op.f("ix_audit_events_chain_id"), "audit_events", ["chain_id"], unique=False)
    op.create_index(op.f("ix_audit_events_client_id"), "audit_events", ["client_id"], unique=False)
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
    op.create_index(
        op.f("ix_gstr2b_snapshots_client_id"), "gstr2b_snapshots", ["client_id"], unique=False
    )
    op.create_table(
        "documents",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("client_id", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("mime", sa.String(), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("original_filename", sa.String(), nullable=False),
        sa.Column("storage_backend", sa.String(), nullable=False),
        sa.Column("storage_key", sa.String(), nullable=False),
        sa.Column("content", sa.LargeBinary(), nullable=True),
        sa.Column("channel", sa.String(), nullable=False),
        sa.Column("uploaded_by", sa.Integer(), nullable=True),
        sa.Column("uploaded_at", _ts(), nullable=False),
        sa.CheckConstraint("size <= 5242880", name="ck_documents_max_5mb"),
        _in("storage_backend", e.StorageBackend),
        sa.CheckConstraint(
            "storage_backend <> 'POSTGRES' OR content IS NOT NULL",
            name="ck_documents_postgres_has_content",
        ),
        sa.ForeignKeyConstraint(["client_id"], ["clients.id"]),
        sa.ForeignKeyConstraint(["uploaded_by"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("client_id", "sha256", name="uq_documents_client_sha256"),
    )
    op.create_index(op.f("ix_documents_client_id"), "documents", ["client_id"], unique=False)
    op.create_table(
        "document_fingerprints",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("document_id", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("value", sa.String(), nullable=False),
        sa.Column("computed_at", _ts(), nullable=False),
        _in("kind", e.FingerprintKind),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("document_id", "kind", name="uq_document_fingerprints_document_kind"),
    )
    op.create_index(
        op.f("ix_document_fingerprints_document_id"),
        "document_fingerprints",
        ["document_id"],
        unique=False,
    )
    op.create_table(
        "gstr2b_records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("snapshot_id", sa.Integer(), nullable=False),
        sa.Column("supplier_gstin", sa.String(), nullable=False),
        sa.Column("invoice_no", sa.String(), nullable=False),
        sa.Column("invoice_no_normalised", sa.String(), nullable=False),
        sa.Column("invoice_date", sa.Date(), nullable=False),
        sa.Column("taxable", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("igst", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("cgst", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("sgst", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("ims_action", sa.String(), nullable=False),
        sa.Column("filing_period", sa.String(), nullable=True),
        _in("ims_action", e.ImsAction),
        sa.ForeignKeyConstraint(["snapshot_id"], ["gstr2b_snapshots.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_gstr2b_records_snapshot_id"), "gstr2b_records", ["snapshot_id"], unique=False
    )
    op.create_table(
        "passports",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("ref", sa.String(), nullable=False),
        sa.Column("client_id", sa.Integer(), nullable=False),
        sa.Column("type", sa.String(), nullable=False),
        sa.Column("state", sa.String(), nullable=False),
        sa.Column("closed_reason", sa.String(), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("opened_at", _ts(), nullable=False),
        sa.Column("closed_by", sa.Integer(), nullable=True),
        sa.Column("closed_at", _ts(), nullable=True),
        _in("type", e.PassportType),
        _in("state", e.PassportState),
        _in("closed_reason", e.ClosedReason, nullable=True),
        sa.CheckConstraint(
            "state <> 'CLOSED' OR (closed_reason IS NOT NULL AND closed_by IS NOT NULL"
            " AND closed_at IS NOT NULL)",
            name="ck_passports_closed_has_reason_user_time",
        ),
        sa.ForeignKeyConstraint(["client_id"], ["clients.id"]),
        sa.ForeignKeyConstraint(["closed_by"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_passports_client_id"), "passports", ["client_id"], unique=False)
    op.create_index(op.f("ix_passports_ref"), "passports", ["ref"], unique=True)
    op.create_table(
        "decision_cards",
        sa.Column("decision_id", sa.String(), nullable=False),
        sa.Column("passport_id", sa.Integer(), nullable=True),
        sa.Column("agent", sa.String(), nullable=False),
        sa.Column("card", sa.JSON(), nullable=False),
        sa.Column("verifier_ok", sa.Boolean(), nullable=False),
        sa.Column("created_at", _ts(), nullable=False),
        _in("agent", e.Agent),
        sa.ForeignKeyConstraint(["passport_id"], ["passports.id"]),
        sa.PrimaryKeyConstraint("decision_id"),
    )
    op.create_index(
        op.f("ix_decision_cards_passport_id"), "decision_cards", ["passport_id"], unique=False
    )
    op.create_table(
        "passport_documents",
        sa.Column("passport_id", sa.Integer(), nullable=False),
        sa.Column("document_id", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(), nullable=False),
        _in("role", e.DocumentRole),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"]),
        sa.ForeignKeyConstraint(["passport_id"], ["passports.id"]),
        sa.PrimaryKeyConstraint("passport_id", "document_id"),
    )
    op.create_table(
        "approvals",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("passport_id", sa.Integer(), nullable=False),
        sa.Column("decision_id", sa.String(), nullable=True),
        sa.Column("action_type", sa.String(), nullable=False),
        sa.Column("requested_by", sa.String(), nullable=False),
        sa.Column("approved_by", sa.Integer(), nullable=True),
        sa.Column("approved_at", _ts(), nullable=True),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("reason", sa.String(), nullable=True),
        _in("status", e.ApprovalStatus),
        sa.CheckConstraint(
            "status <> 'APPROVED' OR (approved_by IS NOT NULL AND approved_at IS NOT NULL)",
            name="ck_approvals_approved_has_user_time",
        ),
        sa.ForeignKeyConstraint(["approved_by"], ["users.id"]),
        sa.ForeignKeyConstraint(["decision_id"], ["decision_cards.decision_id"]),
        sa.ForeignKeyConstraint(["passport_id"], ["passports.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_approvals_passport_id"), "approvals", ["passport_id"], unique=False)
    op.create_table(
        "extractions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("document_id", sa.Integer(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("doc_type", sa.String(), nullable=False),
        sa.Column("fields", sa.JSON(), nullable=False),
        sa.Column("model_name", sa.String(), nullable=False),
        sa.Column("prompt_version", sa.String(), nullable=False),
        sa.Column("decision_card_id", sa.String(), nullable=True),
        sa.Column("created_at", _ts(), nullable=False),
        _in("doc_type", e.DocType),
        sa.ForeignKeyConstraint(["decision_card_id"], ["decision_cards.decision_id"]),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("document_id", "version", name="uq_extractions_document_version"),
    )
    op.create_index(
        op.f("ix_extractions_document_id"), "extractions", ["document_id"], unique=False
    )
    op.create_table(
        "rule_results",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("extraction_id", sa.Integer(), nullable=False),
        sa.Column("passport_id", sa.Integer(), nullable=True),
        sa.Column("rule_id", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("expected", sa.String(), nullable=True),
        sa.Column("actual", sa.String(), nullable=True),
        sa.Column("evidence_refs", sa.JSON(), nullable=False),
        sa.Column("pack_id", sa.String(), nullable=False),
        sa.Column("pack_version", sa.Integer(), nullable=False),
        sa.Column("pack_status", sa.String(), nullable=False),
        sa.Column("valid_date", sa.Date(), nullable=False),
        sa.Column("learned_at", _ts(), nullable=False),
        sa.Column("evaluated_at", _ts(), nullable=False),
        _in("status", e.RuleStatus),
        _in("pack_status", e.PackStatus),
        sa.ForeignKeyConstraint(["extraction_id"], ["extractions.id"]),
        sa.ForeignKeyConstraint(["passport_id"], ["passports.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_rule_results_extraction_id"), "rule_results", ["extraction_id"], unique=False
    )
    op.create_index(
        op.f("ix_rule_results_passport_id"), "rule_results", ["passport_id"], unique=False
    )

    if op.get_bind().dialect.name == "postgresql":
        # RQ-01 / non-negotiable 3: originals are immutable at the database level too.
        op.execute(
            """
            CREATE FUNCTION lg_reject_mutation() RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION '% rows are append-only', TG_TABLE_NAME;
            END;
            $$ LANGUAGE plpgsql;
            """
        )
        for table in IMMUTABLE_TABLES:
            op.execute(
                f"CREATE TRIGGER {table}_immutable BEFORE UPDATE OR DELETE ON {table} "
                "FOR EACH ROW EXECUTE FUNCTION lg_reject_mutation()"
            )
        op.execute(
            "CREATE TRIGGER documents_no_truncate BEFORE TRUNCATE ON documents "
            "FOR EACH STATEMENT EXECUTE FUNCTION lg_reject_mutation()"
        )
        # Passport display ids (LG-0001, ..., LG-9999, LG-10000): race-free under concurrency.
        op.execute("CREATE SEQUENCE passport_ref_seq START 1")
        op.execute(
            """
            CREATE FUNCTION lg_next_passport_ref() RETURNS text AS $$
            DECLARE n bigint := nextval('passport_ref_seq');
            BEGIN
                RETURN 'LG-' || CASE WHEN n < 10000 THEN lpad(n::text, 4, '0') ELSE n::text END;
            END;
            $$ LANGUAGE plpgsql;
            """
        )
        op.execute("ALTER TABLE passports ALTER COLUMN ref SET DEFAULT lg_next_passport_ref()")


def downgrade() -> None:
    """Downgrade schema."""
    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TABLE passports ALTER COLUMN ref DROP DEFAULT")
        op.execute("DROP FUNCTION IF EXISTS lg_next_passport_ref()")
        op.execute("DROP SEQUENCE IF EXISTS passport_ref_seq")
        op.execute("DROP TRIGGER IF EXISTS documents_no_truncate ON documents")
        for table in IMMUTABLE_TABLES:
            op.execute(f"DROP TRIGGER IF EXISTS {table}_immutable ON {table}")
        op.execute("DROP FUNCTION IF EXISTS lg_reject_mutation()")
    op.drop_index(op.f("ix_rule_results_passport_id"), table_name="rule_results")
    op.drop_index(op.f("ix_rule_results_extraction_id"), table_name="rule_results")
    op.drop_table("rule_results")
    op.drop_index(op.f("ix_extractions_document_id"), table_name="extractions")
    op.drop_table("extractions")
    op.drop_index(op.f("ix_approvals_passport_id"), table_name="approvals")
    op.drop_table("approvals")
    op.drop_table("passport_documents")
    op.drop_index(op.f("ix_decision_cards_passport_id"), table_name="decision_cards")
    op.drop_table("decision_cards")
    op.drop_index(op.f("ix_passports_ref"), table_name="passports")
    op.drop_index(op.f("ix_passports_client_id"), table_name="passports")
    op.drop_table("passports")
    op.drop_index(op.f("ix_gstr2b_records_snapshot_id"), table_name="gstr2b_records")
    op.drop_table("gstr2b_records")
    op.drop_index(op.f("ix_document_fingerprints_document_id"), table_name="document_fingerprints")
    op.drop_table("document_fingerprints")
    op.drop_index(op.f("ix_documents_client_id"), table_name="documents")
    op.drop_table("documents")
    op.drop_index(op.f("ix_gstr2b_snapshots_client_id"), table_name="gstr2b_snapshots")
    op.drop_table("gstr2b_snapshots")
    op.drop_index(op.f("ix_audit_events_client_id"), table_name="audit_events")
    op.drop_index(op.f("ix_audit_events_chain_id"), table_name="audit_events")
    op.drop_table("audit_events")
    op.drop_index(op.f("ix_users_client_id"), table_name="users")
    op.drop_table("users")
    op.drop_table("clients")
