"""Add envelope-encryption fields for audit metadata."""

from alembic import op
import sqlalchemy as sa


revision = "20260815_0002"
down_revision = "20260815_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    columns = {column["name"] for column in inspector.get_columns("audit_events")}
    with op.batch_alter_table("audit_events") as batch:
        if "encryption_version" not in columns:
            batch.add_column(sa.Column("encryption_version", sa.Integer(), nullable=False, server_default="0"))
        if "encryption_key_id" not in columns:
            batch.add_column(sa.Column("encryption_key_id", sa.String(160), nullable=True))
        if "encrypted_data_key" not in columns:
            batch.add_column(sa.Column("encrypted_data_key", sa.Text(), nullable=True))
        if "key_wrap_nonce" not in columns:
            batch.add_column(sa.Column("key_wrap_nonce", sa.String(32), nullable=True))
        if "payload_nonce" not in columns:
            batch.add_column(sa.Column("payload_nonce", sa.String(32), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("audit_events") as batch:
        batch.drop_column("payload_nonce")
        batch.drop_column("key_wrap_nonce")
        batch.drop_column("encrypted_data_key")
        batch.drop_column("encryption_key_id")
        batch.drop_column("encryption_version")
