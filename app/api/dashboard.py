import os
from datetime import timezone
from decimal import Decimal, ROUND_HALF_UP
from secrets import compare_digest
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from app.integrations.woocommerce_client import WooCommerceAPIError
from app.services.woocommerce_sync_service import SyncBusy, SyncError, synchronize_woocommerce
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Order, SyncRun
from app.integrations.frankfurter import RateUnavailable, euro_rate
from app.schemas import SyncRunSummary, DashboardSummary, InventoryPage, OrdersPage, WebhookEventsPage, WebhookStatus
from app.services.dashboard_service import (
    get_dashboard_summary,
    get_inventory_page,
    get_orders_page,
    get_webhook_events_page
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.post("/sync-runs")
def trigger_sync(x_sync_token: str = Header(default="")):
    expected = os.getenv("SYNC_OPERATOR_TOKEN")
    if not expected:
        raise HTTPException(503, "Manual synchronization is disabled")
    if not compare_digest(x_sync_token.encode(), expected.encode()):
        raise HTTPException(403, "Operator credential required")
    try:
        return synchronize_woocommerce()
    except SyncBusy as exc:
        raise HTTPException(409, "Synchronization already running") from exc
    except (WooCommerceAPIError, ValidationError, SyncError) as exc:
        raise HTTPException(502, "WooCommerce synchronization failed") from exc
    except (SQLAlchemyError, KeyError) as exc:
        raise HTTPException(503, "Synchronization unavailable") from exc


@router.get("/summary", response_model=DashboardSummary)
def dashboard_summary(db: Session = Depends(get_db)):
    return get_dashboard_summary(db)


@router.get("/products", response_model=InventoryPage)
def dashboard_products(
    q: str = Query(default="", max_length=100),
    source: Literal["local", "woocommerce"] | None = None,
    page: int = Query(default=1, ge=1, le=1_000_000),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return get_inventory_page(
        db,
        q=q,
        source=source,
        page=page,
        page_size=page_size,
    )

@router.get("/orders", response_model=OrdersPage)
def dashboard_orders(
    source: Literal["local", "woocommerce"] | None = None,
    status: str = Query(default="", max_length=30),
    page: int = Query(default=1, ge=1, le=1_000_000),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return get_orders_page(
        db,
        source=source,
        status=status,
        page=page,
        page_size=page_size,
    )

@router.get("/orders/{order_id}/valuation")
def order_valuation(order_id: int, db: Session = Depends(get_db)):
    if not 0 < order_id <= 2**63 - 1:
        raise HTTPException(422, "Invalid order identifier")
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(404, "Order not found")
    if order.total is None or not order.currency:
        raise HTTPException(409, "No monetary total recorded")
    currency, total = order.currency.upper(), order.total
    requested = order.created_at.astimezone(timezone.utc).date()
    db.close()
    try:
        effective, rate = euro_rate(currency, requested)
    except RateUnavailable as exc:
        raise HTTPException(503, "Historical reference rate unavailable") from exc
    converted = (total * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {
        "currency": currency, "original_total": str(total), "euro_total": str(converted),
        "order_date": requested, "effective_date": effective, "rate": str(rate),
    }


@router.get("/webhook-events", response_model=WebhookEventsPage)
def dashboard_webhook_events(
    status: WebhookStatus | None = None,
    page: int = Query(default=1, ge=1, le=1_000_000),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return get_webhook_events_page(
        db,
        status=status,
        page=page,
        page_size=page_size,
    )


@router.get("/sync-runs", response_model=list[SyncRunSummary])
def dashboard_sync_runs(db: Session = Depends(get_db)):
    statement = (
        select(SyncRun)
        .order_by(SyncRun.started_at.desc(), SyncRun.id.desc())
        .limit(20)
    )
    return db.scalars(statement).all()
