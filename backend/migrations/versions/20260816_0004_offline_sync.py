"""Add encrypted offline draft synchronization records and receipts."""

from alembic import op
import sqlalchemy as sa


revision = "20260816_0004"
down_revision = "20260816_0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    existing = set(sa.inspect(op.get_bind()).get_table_names())
    if {"offline_draft_records", "offline_sync_receipts"}.issubset(existing):
        return
    op.create_table(
        "offline_draft_records",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(120), nullable=False),
        sa.Column("client_id", sa.String(80), nullable=False),
        sa.Column("device_id", sa.String(80), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("payload_ciphertext", sa.Text(), nullable=False),
        sa.Column("encryption_version", sa.Integer(), nullable=False),
        sa.Column("encryption_key_id", sa.String(160), nullable=False),
        sa.Column("encrypted_data_key", sa.Text(), nullable=False),
        sa.Column("key_wrap_nonce", sa.String(32), nullable=False),
        sa.Column("payload_nonce", sa.String(32), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("actor_id", sa.String(120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tenant_id", "client_id"),
    )
    op.create_index("ix_offline_draft_records_tenant_id", "offline_draft_records", ["tenant_id"])
    op.create_index("ix_offline_draft_records_status", "offline_draft_records", ["status"])
    op.create_table(
        "offline_sync_receipts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(120), nullable=False),
        sa.Column("record_id", sa.String(36), nullable=False),
        sa.Column("client_id", sa.String(80), nullable=False),
        sa.Column("device_id", sa.String(80), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("idempotent_replay", sa.Boolean(), nullable=False),
        sa.Column("actor_id", sa.String(120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_offline_sync_receipts_tenant_id", "offline_sync_receipts", ["tenant_id"])
    op.create_index("ix_offline_sync_receipts_record_id", "offline_sync_receipts", ["record_id"])


def downgrade() -> None:
    op.drop_table("offline_sync_receipts")
    op.drop_table("offline_draft_records")
