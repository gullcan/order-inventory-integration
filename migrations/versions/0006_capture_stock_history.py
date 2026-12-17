"""Record an initial stock observation and subsequent committed changes."""
from alembic import op
import sqlalchemy as sa

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "stock_history",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("product_id", sa.BigInteger(), nullable=False),
        sa.Column("previous_quantity", sa.Integer(), nullable=True),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("clock_timestamp()")),
    )
    op.create_index("ix_stock_history_product_id_id", "stock_history", ["product_id", "id"])
    op.execute("LOCK TABLE products IN SHARE ROW EXCLUSIVE MODE")
    op.execute("INSERT INTO stock_history (product_id, quantity) SELECT id, stock_quantity FROM products")
    op.execute("""
        CREATE FUNCTION record_stock_observation() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            IF TG_OP = 'INSERT' THEN
                INSERT INTO stock_history (product_id, quantity) VALUES (NEW.id, NEW.stock_quantity);
            ELSIF OLD.stock_quantity IS DISTINCT FROM NEW.stock_quantity THEN
                INSERT INTO stock_history (product_id, previous_quantity, quantity)
                VALUES (NEW.id, OLD.stock_quantity, NEW.stock_quantity);
            END IF;
            RETURN NEW;
        END;
        $$
    """)
    op.execute("""
        CREATE TRIGGER product_stock_observation AFTER INSERT OR UPDATE OF stock_quantity ON products
        FOR EACH ROW EXECUTE FUNCTION record_stock_observation()
    """)


def downgrade():
    op.execute("DROP TRIGGER product_stock_observation ON products")
    op.execute("DROP FUNCTION record_stock_observation()")
    op.drop_table("stock_history")
