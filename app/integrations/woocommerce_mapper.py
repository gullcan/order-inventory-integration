from datetime import datetime, timezone
from decimal import Decimal
from typing import  Literal

from pydantic import BaseModel, Field

class WooProduct(BaseModel):

    id: int = Field(gt=0, strict=True)
    name: str = Field(min_length=1, max_length=200)
    sku: str = Field(max_length=255)

    type: Literal["simple"]
    manage_stock: Literal[True]

    stock_quantity: int = Field(
        ge=0,
        strict=True
    )

class WooOrderItem(BaseModel):

    product_id: int = Field(gt=0, strict=True)
    variation_id: Literal[0] = 0
    quantity: int = Field(gt=0, strict=True)


class WooOrder(BaseModel):

    id: int = Field(gt=0, strict=True)
    status: str = Field(min_length=1, max_length=30)

    total: Decimal = Field(
        ge=0,
        max_digits=14,
        decimal_places=2
    )

    currency: Literal["TRY"]
    date_created_gmt: datetime
    line_items: list[WooOrderItem]


def map_product(product: WooProduct):

    return {
        "source": "woocommerce",
        "external_product_id": product.id,
        "name": product.name,
        "sku": product.sku or None,
        "stock_quantity": product.stock_quantity
    }

def map_order(order:WooOrder):

    created_at = order.date_created_gmt

    if created_at.tzinfo is None:
        created_at = created_at.replace(
            tzinfo=timezone.utc
        )

    return {
        "source": "woocommerce",
        "external_order_id": order.id,
        "status": order.status,
        "total": order.total,
        "currency": order.currency,
        "created_at": created_at
    }