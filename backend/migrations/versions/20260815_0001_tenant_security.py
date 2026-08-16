"""Add tenant isolation and versioned audit signatures."""

from alembic import op
import sqlalchemy as sa

from persistence.models import Base


revision = "20260815_0001"
down_revision = None
branch_labels = None
depends_on = None


def _indexes(inspector, table: str) -> set[str]:
    return {item["name"] for item in inspector.get_indexes(table)}


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = set(inspector.get_table_names())

    if "evaluation_runs" not in existing_tables or "audit_events" not in existing_tables:
        Base.metadata.create_all(bind=bind)
        inspector = sa.inspect(bind)

    evaluation_columns = {column["name"] for column in inspector.get_columns("evaluation_runs")}
    if "tenant_id" not in evaluation_columns:
        with op.batch_alter_table("evaluation_runs") as batch:
            batch.add_column(sa.Column("tenant_id", sa.String(120), nullable=False, server_default="demo-facility"))
        inspector = sa.inspect(bind)
    if "ix_evaluation_runs_tenant_id" not in _indexes(inspector, "evaluation_runs"):
        op.create_index("ix_evaluation_runs_tenant_id", "evaluation_runs", ["tenant_id"])

    audit_columns = {column["name"] for column in inspector.get_columns("audit_events")}
    with op.batch_alter_table("audit_events") as batch:
        if "tenant_id" not in audit_columns:
            batch.add_column(sa.Column("tenant_id", sa.String(120), nullable=False, server_default="demo-facility"))
        if "signature_version" not in audit_columns:
            batch.add_column(sa.Column("signature_version", sa.Integer(), nullable=False, server_default="1"))
    inspector = sa.inspect(bind)
    if "ix_audit_events_tenant_id" not in _indexes(inspector, "audit_events"):
        op.create_index("ix_audit_events_tenant_id", "audit_events", ["tenant_id"])


def downgrade() -> None:
    with op.batch_alter_table("audit_events") as batch:
        batch.drop_index("ix_audit_events_tenant_id")
        batch.drop_column("signature_version")
        batch.drop_column("tenant_id")
    with op.batch_alter_table("evaluation_runs") as batch:
        batch.drop_index("ix_evaluation_runs_tenant_id")
        batch.drop_column("tenant_id")
