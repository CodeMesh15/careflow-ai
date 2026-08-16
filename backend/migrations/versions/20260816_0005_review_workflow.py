"""Add encrypted conflict candidates and immutable reviewer decisions."""

from alembic import op
import sqlalchemy as sa


revision = "20260816_0005"
down_revision = "20260816_0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    existing = set(sa.inspect(op.get_bind()).get_table_names())
    if "offline_conflict_records" not in existing:
        op.create_table(
            "offline_conflict_records",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("tenant_id", sa.String(120), nullable=False),
            sa.Column("record_id", sa.String(36), nullable=False),
            sa.Column("client_id", sa.String(80), nullable=False),
            sa.Column("device_id", sa.String(80), nullable=False),
            sa.Column("base_version", sa.Integer(), nullable=False),
            sa.Column("server_version", sa.Integer(), nullable=False),
            sa.Column("client_content_hash", sa.String(64), nullable=False),
            sa.Column("payload_ciphertext", sa.Text(), nullable=False),
            sa.Column("encryption_version", sa.Integer(), nullable=False),
            sa.Column("encryption_key_id", sa.String(160), nullable=False),
            sa.Column("encrypted_data_key", sa.Text(), nullable=False),
            sa.Column("key_wrap_nonce", sa.String(32), nullable=False),
            sa.Column("payload_nonce", sa.String(32), nullable=False),
            sa.Column("status", sa.String(30), nullable=False),
            sa.Column("resolution", sa.String(40), nullable=True),
            sa.Column("actor_id", sa.String(120), nullable=False),
            sa.Column("resolved_by", sa.String(120), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
            sa.UniqueConstraint("tenant_id", "record_id", "server_version", "client_content_hash"),
        )
        op.create_index("ix_offline_conflict_records_tenant_id", "offline_conflict_records", ["tenant_id"])
        op.create_index("ix_offline_conflict_records_record_id", "offline_conflict_records", ["record_id"])
        op.create_index("ix_offline_conflict_records_status", "offline_conflict_records", ["status"])
    if "review_decisions" not in existing:
        op.create_table(
            "review_decisions",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("tenant_id", sa.String(120), nullable=False),
            sa.Column("record_id", sa.String(36), nullable=False),
            sa.Column("conflict_id", sa.String(36), nullable=True),
            sa.Column("record_version", sa.Integer(), nullable=False),
            sa.Column("action", sa.String(40), nullable=False),
            sa.Column("note_ciphertext", sa.Text(), nullable=False),
            sa.Column("encryption_version", sa.Integer(), nullable=False),
            sa.Column("encryption_key_id", sa.String(160), nullable=False),
            sa.Column("encrypted_data_key", sa.Text(), nullable=False),
            sa.Column("key_wrap_nonce", sa.String(32), nullable=False),
            sa.Column("payload_nonce", sa.String(32), nullable=False),
            sa.Column("actor_id", sa.String(120), nullable=False),
            sa.Column("actor_role", sa.String(40), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_review_decisions_tenant_id", "review_decisions", ["tenant_id"])
        op.create_index("ix_review_decisions_record_id", "review_decisions", ["record_id"])
        op.create_index("ix_review_decisions_conflict_id", "review_decisions", ["conflict_id"])
        op.create_index("ix_review_decisions_action", "review_decisions", ["action"])
    if "offline_draft_records" in existing:
        op.execute(sa.text(
            "UPDATE offline_draft_records SET status = 'pending_review' WHERE status = 'synced'"
        ))


def downgrade() -> None:
    op.drop_table("review_decisions")
    op.drop_table("offline_conflict_records")
