"""chat channels: links, link codes, chat state, seen updates, outbox, buttons (S3, PR 7a)

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-11

New tables only. `channel_links` is append-only: it records who connected which chat, and when.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0007"
down_revision: Union[str, Sequence[str], None] = "0006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _when(name: str, nullable: bool = False) -> sa.Column:
    return sa.Column(name, sa.DateTime(timezone=True), nullable=nullable)


def _text(name: str) -> sa.Column:
    return sa.Column(name, sa.String(), nullable=False)


def upgrade() -> None:
    op.create_table(
        "channel_links",
        sa.Column("id", sa.Integer(), nullable=False),
        _text("channel"),
        _text("chat_id"),
        _text("business_id"),
        _text("person_id"),
        _text("event"),
        _when("created_at"),
        sa.CheckConstraint("event IN ('linked', 'unlinked')", name="ck_channel_links_event"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_channel_links_chat_id"), "channel_links", ["chat_id"])
    op.create_table(
        "link_codes",
        sa.Column("id", sa.Integer(), nullable=False),
        _text("channel"),
        _text("code_sha256"),
        _text("business_id"),
        _text("person_id"),
        _when("expires_at"),
        _when("used_at", nullable=True),
        _when("created_at"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code_sha256", name="uq_link_codes_sha256"),
    )
    op.create_table(
        "channel_chats",
        _text("channel"),
        _text("chat_id"),
        sa.Column("demo_day", sa.Date(), nullable=True),
        sa.Column("listed", sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint("channel", "chat_id"),
    )
    op.create_table(
        "channel_updates",
        _text("channel"),
        _text("update_id"),
        _when("received_at"),
        sa.PrimaryKeyConstraint("channel", "update_id"),
    )
    op.create_table(
        "channel_outbox",
        _text("channel"),
        _text("chat_id"),
        _text("dedupe_key"),
        _when("sent_at"),
        sa.PrimaryKeyConstraint("channel", "chat_id", "dedupe_key"),
    )
    op.create_table(
        "channel_buttons",
        _text("id"),
        _text("channel"),
        _text("chat_id"),
        _text("business_id"),
        _text("person_id"),
        sa.Column("data", sa.JSON(), nullable=False),
        _when("created_at"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_channel_buttons_chat_id"), "channel_buttons", ["chat_id"])
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "CREATE TRIGGER channel_links_immutable BEFORE UPDATE OR DELETE ON channel_links "
            "FOR EACH ROW EXECUTE FUNCTION lg_reject_mutation()"
        )


def downgrade() -> None:
    """Refuses if a chat was ever linked: that record is kept."""
    if op.get_bind().execute(sa.text("SELECT count(*) FROM channel_links")).scalar_one():
        raise RuntimeError("channel_links holds rows; downgrading would lose the record.")
    for table in (
        "channel_buttons",
        "channel_outbox",
        "channel_updates",
        "channel_chats",
        "link_codes",
        "channel_links",
    ):
        op.drop_table(table)
