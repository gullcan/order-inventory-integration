"""Add synchronization run history."""

from alembic import op
import sqlalchemy as sa


revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "sync_runs",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("trigger", sa.String(20), nullable=False),
        sa.Column("webhook_event_id", sa.BigInteger(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column(
            "started_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("products_synchronized", sa.Integer(), nullable=True),
        sa.Column("orders_synchronized", sa.Integer(), nullable=True),
        sa.Column("order_items_synchronized", sa.Integer(), nullable=True),
        sa.Column("error_type", sa.String(255), nullable=True),
        sa.CheckConstraint(
            "status IN ('started', 'succeeded', 'failed')",
            name="ck_sync_runs_status",
        ),
        sa.CheckConstraint(
            "(trigger = 'manual' AND webhook_event_id IS NULL) OR "
            "(trigger = 'webhook' AND webhook_event_id IS NOT NULL)",
            name="ck_sync_runs_trigger",
        ),
    )


def downgrade() -> None:
    op.drop_table("sync_runs")