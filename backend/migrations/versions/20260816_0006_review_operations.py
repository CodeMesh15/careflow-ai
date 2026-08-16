"""Add reviewer assignments, SLA policies, and notifications."""

from alembic import op
import sqlalchemy as sa


revision = "20260816_0006"
down_revision = "20260816_0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    existing = set(sa.inspect(op.get_bind()).get_table_names())
    if "review_assignments" not in existing:
        op.create_table(
            "review_assignments",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("tenant_id", sa.String(120), nullable=False),
            sa.Column("record_id", sa.String(36), nullable=False),
            sa.Column("assignee_id", sa.String(120), nullable=False),
            sa.Column("priority", sa.String(20), nullable=False),
            sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("status", sa.String(30), nullable=False),
            sa.Column("version", sa.Integer(), nullable=False),
            sa.Column("assigned_by", sa.String(120), nullable=False),
            sa.Column("completed_by", sa.String(120), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("tenant_id", "record_id"),
        )
        op.create_index("ix_review_assignments_tenant_id", "review_assignments", ["tenant_id"])
        op.create_index("ix_review_assignments_record_id", "review_assignments", ["record_id"])
        op.create_index("ix_review_assignments_assignee_id", "review_assignments", ["assignee_id"])
        op.create_index("ix_review_assignments_priority", "review_assignments", ["priority"])
        op.create_index("ix_review_assignments_due_at", "review_assignments", ["due_at"])
        op.create_index("ix_review_assignments_status", "review_assignments", ["status"])
    if "review_sla_policies" not in existing:
        op.create_table(
            "review_sla_policies",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("tenant_id", sa.String(120), nullable=False),
            sa.Column("priority", sa.String(20), nullable=False),
            sa.Column("target_minutes", sa.Integer(), nullable=False),
            sa.Column("version", sa.Integer(), nullable=False),
            sa.Column("updated_by", sa.String(120), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("tenant_id", "priority"),
        )
        op.create_index("ix_review_sla_policies_tenant_id", "review_sla_policies", ["tenant_id"])
        op.create_index("ix_review_sla_policies_priority", "review_sla_policies", ["priority"])
    if "review_notifications" not in existing:
        op.create_table(
            "review_notifications",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("tenant_id", sa.String(120), nullable=False),
            sa.Column("recipient_id", sa.String(120), nullable=False),
            sa.Column("record_id", sa.String(36), nullable=False),
            sa.Column("assignment_id", sa.String(36), nullable=False),
            sa.Column("kind", sa.String(40), nullable=False),
            sa.Column("dedupe_key", sa.String(180), nullable=False),
            sa.Column("status", sa.String(20), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
            sa.UniqueConstraint("tenant_id", "recipient_id", "dedupe_key"),
        )
        op.create_index("ix_review_notifications_tenant_id", "review_notifications", ["tenant_id"])
        op.create_index("ix_review_notifications_recipient_id", "review_notifications", ["recipient_id"])
        op.create_index("ix_review_notifications_record_id", "review_notifications", ["record_id"])
        op.create_index("ix_review_notifications_assignment_id", "review_notifications", ["assignment_id"])
        op.create_index("ix_review_notifications_kind", "review_notifications", ["kind"])
        op.create_index("ix_review_notifications_status", "review_notifications", ["status"])
        op.create_index("ix_review_notifications_created_at", "review_notifications", ["created_at"])


def downgrade() -> None:
    op.drop_table("review_notifications")
    op.drop_table("review_sla_policies")
    op.drop_table("review_assignments")
