from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    String,
    Integer,
    ForeignKey,
    DateTime,
    Numeric,
    Identity,
    Index,
    CheckConstraint,
    UniqueConstraint,
    func
)

from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Product(Base):

    __tablename__ = "products"

    id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    source: Mapped[str] = mapped_column(
        String(30),
        server_default="local"
    )

    external_product_id: Mapped[int | None] = (
        mapped_column(BigInteger)
    )

    sku: Mapped[str | None] = mapped_column(
        String(255)
    )

    name: Mapped[str] = mapped_column(
        String(200)
    )

    stock_quantity: Mapped[int] = mapped_column(
        Integer,
        default=0
    )

    __table_args__ = (
        CheckConstraint(
            "stock_quantity >= 0",
            name="check_positive_stock"
        ),
        UniqueConstraint(
            "source",
            "external_product_id",
            name="uq_products_source_external"
        ),
    )


class StockObservation(Base):
    __tablename__ = "stock_history"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    product_id: Mapped[int] = mapped_column(BigInteger)
    previous_quantity: Mapped[int | None] = mapped_column(Integer)
    quantity: Mapped[int] = mapped_column(Integer)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.clock_timestamp())
    __table_args__ = (Index("ix_stock_history_product_id_id", "product_id", "id"),)


class Order(Base):

    __tablename__ = "orders"

    order_id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    source: Mapped[str] = mapped_column(
        String(30),
        server_default="local"
    )

    external_order_id: Mapped[int] = (
        mapped_column(BigInteger)
    )

    status: Mapped[str] = mapped_column(
        String(30),
        server_default="processed"
    )

    total: Mapped[Decimal | None] = (
        mapped_column(Numeric(14, 2))
    )

    currency: Mapped[str | None] = mapped_column(
        String(3)
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint(
            "source",
            "external_order_id",
            name="uq_orders_source_external"
        ),
    )


class OrderItem(Base):

    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.order_id")
    )

    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id")
    )

    line_number: Mapped[int] = mapped_column(
        Integer
    )

    quantity: Mapped[int] = mapped_column(
        Integer
    )

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="check_item_quantity"
        ),
        UniqueConstraint(
            "order_id",
            "line_number",
            name="uq_order_item_line"
        ),
    )

class WebhookEvent(Base):

    __tablename__ = "webhook_events"

    id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True
    )

    webhook_id: Mapped[str] = mapped_column(
        String(100)
    )

    delivery_id: Mapped[str] = mapped_column(
        String(100)
    )

    topic: Mapped[str] = mapped_column(
        String(50)
    )

    resource_id: Mapped[int] = mapped_column(
        BigInteger
    )

    payload_sha256: Mapped[str] = mapped_column(
        String(64)
    )

    status: Mapped[str] = mapped_column(
        String(20),
        server_default="pending"
    )

    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    attempt_count: Mapped[int] = mapped_column(
    Integer,
    server_default="0"
    )

    next_attempt_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    processed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    last_error: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    __table_args__ = (
        UniqueConstraint(
            "webhook_id",
            "delivery_id",
            "payload_sha256",
            name="uq_webhook_delivery"
        ),
        CheckConstraint(
            "status IN ('pending', 'processed', 'failed')",
            name="check_webhook_status"
        ),
    )

class SyncRun(Base):
    __tablename__ = "sync_runs"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    trigger: Mapped[str] = mapped_column(String(20))
    webhook_event_id: Mapped[int | None] = mapped_column(BigInteger)
    status: Mapped[str] = mapped_column(String(20))

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    products_synchronized: Mapped[int | None] = mapped_column(Integer)
    orders_synchronized: Mapped[int | None] = mapped_column(Integer)
    order_items_synchronized: Mapped[int | None] = mapped_column(Integer)
    error_type: Mapped[str | None] = mapped_column(String(255))

    __table_args__ = (
        CheckConstraint(
            "status IN ('started', 'succeeded', 'failed')",
            name="ck_sync_runs_status",
        ),
        CheckConstraint(
            "(trigger = 'manual' AND webhook_event_id IS NULL) OR "
            "(trigger = 'webhook' AND webhook_event_id IS NOT NULL)",
            name="ck_sync_runs_trigger",
        ),
    )
