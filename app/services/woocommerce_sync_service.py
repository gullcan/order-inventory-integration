from sqlalchemy import delete, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Product, Order, OrderItem

from app.integrations.woocommerce_client import (
    WooCommerceClient
)

from app.integrations.woocommerce_mapper import (
    WooProduct,
    WooOrder,
    map_product,
    map_order
)


class SyncError(RuntimeError):
    pass


def upsert_product(
    db: Session,
    product: WooProduct
):

    values = map_product(product)

    stmt = insert(Product).values(**values)

    stmt = stmt.on_conflict_do_update(
        constraint="uq_products_source_external",
        set_={
            "name": stmt.excluded.name,
            "sku": stmt.excluded.sku,
            "stock_quantity":
                stmt.excluded.stock_quantity
        }
    ).returning(Product.id)

    return db.execute(stmt).scalar_one()


def upsert_order(
    db: Session,
    order: WooOrder
):

    values = map_order(order)

    stmt = insert(Order).values(**values)

    stmt = stmt.on_conflict_do_update(
        constraint="uq_orders_source_external",
        set_={
            "status": stmt.excluded.status,
            "total": stmt.excluded.total,
            "currency": stmt.excluded.currency
        }
    ).returning(Order.order_id)

    return db.execute(stmt).scalar_one()


def sync_order_items(
    db: Session,
    internal_order_id: int,
    order: WooOrder,
    product_mapping: dict[int, int]
):

    for line_number, item in enumerate(
        order.line_items,
        start=1
    ):

        internal_product_id = product_mapping.get(
            item.product_id
        )

        if internal_product_id is None:
            raise SyncError(
                f"Product mapping not found: "
                f"{item.product_id}"
            )

        stmt = insert(OrderItem).values(
            order_id=internal_order_id,
            product_id=internal_product_id,
            line_number=line_number,
            quantity=item.quantity
        )

        stmt = stmt.on_conflict_do_update(
            constraint="uq_order_item_line",
            set_={
                "product_id":
                    stmt.excluded.product_id,
                "quantity":
                    stmt.excluded.quantity
            }
        )

        db.execute(stmt)

    # Remove obsolete order lines.
    db.execute(
        delete(OrderItem).where(
            OrderItem.order_id == internal_order_id,
            OrderItem.line_number >
                len(order.line_items)
        )
    )


def synchronize_woocommerce():

    with SessionLocal.begin() as db:

        # Prevent overlapping synchronization jobs.
        lock_acquired = db.scalar(
            text(
                "SELECT pg_try_advisory_xact_lock(24001, 1)"
            )
        )

        if not lock_acquired:
            raise SyncError(
                "Another synchronization is running"
            )

        with WooCommerceClient() as client:

            raw_products = client.get_products()
            raw_orders = client.get_orders()

        # Validate external data before persistence.
        products = [
            WooProduct.model_validate(product)
            for product in raw_products
        ]

        orders = [
            WooOrder.model_validate(order)
            for order in raw_orders
        ]

        product_mapping = {}

        # Synchronize products first.
        for product in products:

            internal_id = upsert_product(
                db,
                product
            )

            product_mapping[product.id] = internal_id

        # Synchronize orders and their line items.
        order_items_count = 0

        for order in orders:

            internal_order_id = upsert_order(
                db,
                order
            )

            sync_order_items(
                db,
                internal_order_id,
                order,
                product_mapping
            )

            order_items_count += len(order.line_items)

        result = {
            "status": "success",
            "products_synchronized": len(products),
            "orders_synchronized": len(orders),
            "order_items_synchronized":
                order_items_count
        }

    return result