from alembic import op
import sqlalchemy as sa


revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():

    op.create_table(
        "products",
        sa.Column(
            "id",
            sa.BigInteger(),
            primary_key=True,
            autoincrement=False
        ),
        sa.Column(
            "name",
            sa.String(200),
            nullable=False
        ),
        sa.Column(
            "stock_quantity",
            sa.Integer(),
            nullable=False
        ),
        sa.CheckConstraint(
            "stock_quantity >= 0",
            name="check_positive_stock"
        )
    )

    op.create_table(
        "orders",
        sa.Column(
            "order_id",
            sa.BigInteger(),
            primary_key=True,
            autoincrement=False
        ),
        sa.Column(
            "product_id",
            sa.BigInteger(),
            sa.ForeignKey("products.id"),
            nullable=False
        ),
        sa.Column(
            "quantity",
            sa.Integer(),
            nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False
        ),
        sa.CheckConstraint(
            "quantity > 0",
            name="check_positive_quantity"
        )
    )


def downgrade():
    op.drop_table("orders")
    op.drop_table("products")