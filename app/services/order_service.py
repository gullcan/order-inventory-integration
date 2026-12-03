from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Product, Order, OrderItem
from app.schemas import OrderCreate


def process_order(db: Session, data: OrderCreate):

    try:
        with db.begin():

            existing_order = db.scalar(
                select(Order).where(
                    Order.source == "local",
                    Order.external_order_id == data.order_id
                )
            )

            if existing_order:
                raise HTTPException(
                    status_code=409,
                    detail="Order already exists"
                )

            product = db.scalar(
                select(Product)
                .where(Product.id == data.product_id)
                .with_for_update()
            )

            if product is None:
                raise HTTPException(
                    status_code=404,
                    detail="Product not found"
                )

            if product.source != "local":
                raise HTTPException(
                    status_code=409,
                    detail="External inventory is read-only"
                )

            if product.stock_quantity < data.quantity:
                raise HTTPException(
                    status_code=409,
                    detail="Insufficient stock"
                )

            product.stock_quantity -= data.quantity

            order = Order(
                source="local",
                external_order_id=data.order_id,
                status="processed"
            )

            db.add(order)
            db.flush()

            order_item = OrderItem(
                order_id=order.order_id,
                product_id=product.id,
                line_number=1,
                quantity=data.quantity
            )

            db.add(order_item)

            result = {
                "message": "Order processed",
                "order_id": data.order_id,
                "internal_order_id": order.order_id,
                "remaining_stock": product.stock_quantity
            }

        return result

    except IntegrityError as exc:

        constraint = getattr(
            getattr(exc.orig, "diag", None),
            "constraint_name",
            None
        )

        if constraint == "uq_orders_source_external":
            raise HTTPException(
                status_code=409,
                detail="Order already exists"
            ) from exc

        raise