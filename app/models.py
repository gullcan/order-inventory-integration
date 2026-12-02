from datetime import datetime

from sqlalchemy import (
    BigInteger,
    String,
    Integer,
    ForeignKey,
    DateTime,
    CheckConstraint,
    func
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True,
        autoincrement=False
    )

    name: Mapped[str] = mapped_column(
        String(200)
    )

    stock_quantity: Mapped[int] = mapped_column(
        Integer, default=0
    )

    __table_args__ = (
        CheckConstraint(
            stock_quantity >= 0,
            name="check_positive_stock"
        ),
    )

class Order(Base):
    __tablename__ = "orders"

    order_id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True,
        autoincrement=False
    )

    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id")
    )

    quantity: Mapped[int] = mapped_column(Integer)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="check_positive_quantity"
        ),
    )



