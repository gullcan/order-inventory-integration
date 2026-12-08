from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Product

from app.services.dashboard_service import get_webhook_events_page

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

class FailedWebhookArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    limit: int = Field(default=5, ge=1, le=20)


def get_failed_webhook_events(db: Session, args: FailedWebhookArgs) -> dict:
    page = get_webhook_events_page(
        db,
        status="failed",
        page=1,
        page_size=args.limit,
    )

    events = [
        {
            "event_id": event.id,
            "topic": event.topic,
            "resource_id": event.resource_id,
            "attempt_count": event.attempt_count,
            "last_error": event.last_error,
            "received_at": event.received_at.isoformat(),
        }
        for event in page.items
    ]

    return {
        "limit": args.limit,
        "returned_count": len(events),
        "has_more": page.has_next,
        "events": events,
    }