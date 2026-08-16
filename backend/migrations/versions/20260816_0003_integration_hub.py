"""Add tenant-scoped integration connectors, mappings, deliveries, and receipts."""

from alembic import op
import sqlalchemy as sa


revision = "20260816_0003"
down_revision = "20260815_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    existing = set(sa.inspect(op.get_bind()).get_table_names())
    integration_tables = {
        "integration_connectors", "integration_mappings",
        "integration_deliveries", "integration_receipts",
    }
    if integration_tables.issubset(existing):
        return
    op.create_table(
        "integration_connectors",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(120), nullable=False),
        sa.Column("connector_key", sa.String(80), nullable=False),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("connector_type", sa.String(80), nullable=False),
        sa.Column("mode", sa.String(30), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("capabilities_json", sa.Text(), nullable=False),
        sa.Column("last_success_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tenant_id", "connector_key"),
    )
    op.create_index("ix_integration_connectors_tenant_id", "integration_connectors", ["tenant_id"])
    op.create_index("ix_integration_connectors_status", "integration_connectors", ["status"])
    op.create_table(
        "integration_mappings",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(120), nullable=False),
        sa.Column("connector_id", sa.String(36), nullable=False),
        sa.Column("resource_type", sa.String(80), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("mappings_json", sa.Text(), nullable=False),
        sa.Column("actor_id", sa.String(120), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tenant_id", "connector_id", "resource_type"),
    )
    op.create_index("ix_integration_mappings_tenant_id", "integration_mappings", ["tenant_id"])
    op.create_table(
        "integration_deliveries",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(120), nullable=False),
        sa.Column("connector_id", sa.String(36), nullable=False),
        sa.Column("idempotency_key", sa.String(120), nullable=False),
        sa.Column("payload_type", sa.String(80), nullable=False),
        sa.Column("payload_hash", sa.String(64), nullable=False),
        sa.Column("payload_ciphertext", sa.Text(), nullable=False),
        sa.Column("encryption_version", sa.Integer(), nullable=False),
        sa.Column("encryption_key_id", sa.String(160), nullable=False),
        sa.Column("encrypted_data_key", sa.Text(), nullable=False),
        sa.Column("key_wrap_nonce", sa.String(32), nullable=False),
        sa.Column("payload_nonce", sa.String(32), nullable=False),
        sa.Column("status", sa.String(40), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("max_attempts", sa.Integer(), nullable=False),
        sa.Column("error_code", sa.String(80), nullable=True),
        sa.Column("created_by", sa.String(120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tenant_id", "idempotency_key"),
    )
    op.create_index("ix_integration_deliveries_tenant_id", "integration_deliveries", ["tenant_id"])
    op.create_index("ix_integration_deliveries_status", "integration_deliveries", ["status"])
    op.create_table(
        "integration_receipts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tenant_id", sa.String(120), nullable=False),
        sa.Column("delivery_id", sa.String(36), nullable=False),
        sa.Column("attempt_number", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(40), nullable=False),
        sa.Column("external_id", sa.String(160), nullable=True),
        sa.Column("response_code", sa.Integer(), nullable=True),
        sa.Column("payload_hash", sa.String(64), nullable=False),
        sa.Column("error_code", sa.String(80), nullable=True),
        sa.Column("details_json", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("delivery_id", "attempt_number"),
    )
    op.create_index("ix_integration_receipts_tenant_id", "integration_receipts", ["tenant_id"])
    op.create_index("ix_integration_receipts_delivery_id", "integration_receipts", ["delivery_id"])


def downgrade() -> None:
    op.drop_table("integration_receipts")
    op.drop_table("integration_deliveries")
    op.drop_table("integration_mappings")
    op.drop_table("integration_connectors")
