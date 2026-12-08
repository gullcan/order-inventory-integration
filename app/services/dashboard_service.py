from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import Order, OrderItem, Product, WebhookEvent
from app.schemas import (
    DashboardOrder,
    DashboardOrderItem,
    DashboardSummary,
    InventoryPage,
    InventoryProduct,
    OrdersPage,
)


def get_dashboard_summary(
    db: Session
) -> DashboardSummary:

    stmt = select(

        select(func.count())
        .select_from(Product)
        .scalar_subquery()
        .label("total_products"),

        select(func.count())
        .select_from(Order)
        .scalar_subquery()
        .label("total_orders"),

        select(func.count())
        .select_from(WebhookEvent)
        .scalar_subquery()
        .label("total_events"),

        select(func.count())
        .select_from(WebhookEvent)
        .where(WebhookEvent.status == "processed")
        .scalar_subquery()
        .label("processed_events"),

        select(func.count())
        .select_from(WebhookEvent)
        .where(WebhookEvent.status == "pending")
        .scalar_subquery()
        .label("pending_events"),

        select(func.count())
        .select_from(WebhookEvent)
        .where(WebhookEvent.status == "failed")
        .scalar_subquery()
        .label("failed_events")
    )

    result = db.execute(stmt).mappings().one()

    return DashboardSummary.model_validate(
        dict(result)
    )


def get_inventory_page(
    db: Session,
    *,
    q: str,
    source: str | None,
    page: int,
    page_size: int,
) -> InventoryPage:
    statement = select(Product)
    search = q.strip()

    if search:
        statement = statement.where(
            or_(
                Product.name.icontains(search, autoescape=True),
                Product.sku.icontains(search, autoescape=True),
            )
        )

    if source is not None:
        statement = statement.where(Product.source == source)

    statement = (
        statement
        .order_by(Product.id)
        .offset((page - 1) * page_size)
        .limit(page_size + 1)
    )

    products = db.scalars(statement).all()

    return InventoryPage(
        items=[
            InventoryProduct.model_validate(product)
            for product in products[:page_size]
        ],
        has_next=len(products) > page_size,
    )


def get_orders_page(
    db: Session,
    *,
    source: str | None,
    status: str,
    page: int,
    page_size: int,
) -> OrdersPage:
    statement = select(Order)

    if source is not None:
        statement = statement.where(Order.source == source)

    normalized_status = status.strip().lower()
    if normalized_status:
        statement = statement.where(
            func.lower(Order.status) == normalized_status
        )

    statement = (
        statement
        .order_by(Order.created_at.desc(), Order.order_id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size + 1)
    )
    rows = db.scalars(statement).all()
    orders = [
        DashboardOrder.model_validate(row)
        for row in rows[:page_size]
    ]

    if orders:
        orders_by_id = {order.order_id: order for order in orders}

        item_statement = (
            select(
                OrderItem.order_id,
                OrderItem.line_number,
                OrderItem.product_id,
                Product.name.label("product_name"),
                OrderItem.quantity,
            )
            .join(Product, Product.id == OrderItem.product_id)
            .where(OrderItem.order_id.in_(list(orders_by_id)))
            .order_by(OrderItem.order_id, OrderItem.line_number)
        )

        for row in db.execute(item_statement):
            orders_by_id[row.order_id].items.append(
                DashboardOrderItem(
                    line_number=row.line_number,
                    product_id=row.product_id,
                    product_name=row.product_name,
                    quantity=row.quantity,
                )
            )

    return OrdersPage(items=orders, has_next=len(rows) > page_size)
