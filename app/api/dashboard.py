from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import DashboardSummary, InventoryPage, OrdersPage, WebhookEventsPage, WebhookStatus
from app.services.dashboard_service import (
    get_dashboard_summary,
    get_inventory_page,
    get_orders_page,
    get_webhook_events_page
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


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
