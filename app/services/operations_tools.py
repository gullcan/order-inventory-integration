from datetime import datetime, timedelta, timezone
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models import Order, Product, StockObservation, SyncRun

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


class RecentArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    limit: int = Field(default=10, ge=1, le=30)


class HistoryArgs(RecentArgs):
    product_id: int = Field(gt=0, le=2**63 - 1)


class WindowArgs(RecentArgs):
    days: int = Field(default=7, ge=1, le=90)


def limited_rows(db: Session, statement, limit: int) -> dict:
    rows = db.execute(statement.limit(limit + 1)).mappings().all()
    records = [
        {key: value.isoformat() if isinstance(value, datetime) else value
         for key, value in row.items()}
        for row in rows[:limit]
    ]
    return {"records": records, "returned_count": len(records), "has_more": len(rows) > limit}


def get_product_stock_history(db: Session, args: HistoryArgs) -> dict:
    history = StockObservation
    statement = select(history.observed_at, history.previous_quantity, history.quantity).where(
        history.product_id == args.product_id
    ).order_by(history.id.desc())
    return {"product_id": args.product_id, **limited_rows(db, statement, args.limit)}


def get_stock_decreases(db: Session, args: WindowArgs) -> dict:
    history = StockObservation
    since = datetime.now(timezone.utc) - timedelta(days=args.days)
    statement = select(history.product_id, history.observed_at, history.previous_quantity, history.quantity).where(
        history.observed_at >= since, history.quantity < history.previous_quantity
    ).order_by(history.observed_at.desc(), history.id.desc())
    return {"since": since.isoformat(), **limited_rows(db, statement, args.limit)}


def get_order_summary(db: Session, args: WindowArgs) -> dict:
    since = datetime.now(timezone.utc) - timedelta(days=args.days)
    statement = select(Order.source, Order.status, func.count().label("order_count")).where(
        Order.created_at >= since
    ).group_by(Order.source, Order.status).order_by(Order.source, Order.status)
    return {"created_since": since.isoformat(), **limited_rows(db, statement, args.limit)}


def get_pending_orders(db: Session, args: WindowArgs) -> dict:
    cutoff = datetime.now(timezone.utc) - timedelta(days=args.days)
    statement = select(Order.order_id, Order.source, Order.status, Order.created_at).where(
        Order.status == "pending", Order.created_at <= cutoff
    ).order_by(Order.created_at.asc(), Order.order_id.asc())
    return {"created_on_or_before": cutoff.isoformat(), **limited_rows(db, statement, args.limit)}


def get_sync_status(db: Session, args: RecentArgs) -> dict:
    statement = select(SyncRun.id, SyncRun.trigger, SyncRun.status, SyncRun.started_at,
                       SyncRun.finished_at, SyncRun.error_type).order_by(SyncRun.started_at.desc(), SyncRun.id.desc())
    return limited_rows(db, statement, args.limit)
