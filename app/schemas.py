from pydantic import BaseModel, ConfigDict, Field

from datetime import datetime
from decimal import Decimal

from typing import Literal


class OrderCreate(BaseModel):
    order_id: int = Field(gt=0)
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0)


class DashboardSummary(BaseModel):
    total_products: int
    total_orders: int
    total_events: int
    processed_events: int
    pending_events: int
    failed_events: int


class InventoryProduct(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    sku: str | None
    stock_quantity: int = Field(ge=0)
    source: str
    external_product_id: int | None


class InventoryPage(BaseModel):
    items: list[InventoryProduct]
    has_next: bool


class DashboardOrderItem(BaseModel):
    line_number: int
    product_id: int
    product_name: str
    quantity: int = Field(gt=0)


class DashboardOrder(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    order_id: int
    external_order_id: int
    source: str
    status: str
    total: Decimal | None
    currency: str | None
    created_at: datetime
    items: list[DashboardOrderItem] = Field(default_factory=list)


class OrdersPage(BaseModel):
    items: list[DashboardOrder]
    has_next: bool

WebhookStatus = Literal["pending", "processed", "failed"]


class DashboardWebhookEvent(BaseModel):
    id: str
    topic: str
    resource_id: str
    status: WebhookStatus
    attempt_count: int = Field(ge=0)
    last_error: str | None
    received_at: datetime
    processed_at: datetime | None
    next_attempt_at: datetime | None


class WebhookEventsPage(BaseModel):
    items: list[DashboardWebhookEvent]
    has_next: bool


class SyncRunSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    trigger: Literal["manual", "webhook"]
    webhook_event_id: int | None
    status: Literal["started", "succeeded", "failed"]
    started_at: datetime
    finished_at: datetime | None
    products_synchronized: int | None
    orders_synchronized: int | None
    order_items_synchronized: int | None
    error_type: str | None
