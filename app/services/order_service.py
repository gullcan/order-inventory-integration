from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Product, Order
from app.schemas import OrderCreate

def process_order(db: Session, data: OrderCreate):

    try:
        with db.begin():

            existing_order = db.get(
                Order, data.order_id
            )

            if existing_order:
                raise HTTPException(
                    status_code=409,
                    detail=f"Order already exists."
                )

            product = db.scalar(
                select(Product)
                .where(Product.id == data.product_id)
                .with_for_update()
            )

            if product is None:
                raise HTTPException(
                    status_code=404,
                    detail=f"Product not found."
                )

            if product.stock_quantity < data.quantity:
                raise HTTPException(
                    status_code=409,
                    detail=f"Insufficient stock"
                )

            product.stock_quantity -= data.quantity

            order = Order(
                order_id=data.order_id,
                product_id=data.product_id,
                quantity=data.quantity
            )

            db.add(order)

            result = {
                "message": "Order processed",
                "order_id": data.order_id,
                "remaining_stock": product.stock_quantity
            }

            return result

    except IntegrityError as exc:
        if getattr(exc.orig, 'pgcode', None) == '23505':
            raise HTTPException(
                status_code=409,
                detail=f"Order already exists."
            ) from exc

        raise
    