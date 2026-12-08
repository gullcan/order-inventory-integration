from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Product


class LowStockArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    threshold: int = Field(ge=0)
    limit: int = Field(default=10, ge=1, le=50)


class LowStockProduct(BaseModel):
    id: int
    name: str
    sku: str | None
    source: str
    stock_quantity: int


def get_low_stock_products(
    db: Session,
    args: LowStockArgs,
) -> list[LowStockProduct]:
    statement = (
        select(
            Product.id,
            Product.name,
            Product.sku,
            Product.source,
            Product.stock_quantity,
        )
        .where(Product.stock_quantity <= args.threshold)
        .order_by(Product.stock_quantity.asc(), Product.id.asc())
        .limit(args.limit)
    )

    rows = db.execute(statement).mappings()
    return [LowStockProduct.model_validate(row) for row in rows]