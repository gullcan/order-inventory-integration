import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models import Product
from app.services.operations_tools import LowStockArgs, get_low_stock_products


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Product.__table__.create(engine)

    try:
        with Session(engine) as session:
            session.add_all([
                Product(id=1, name="Bag", source="local", stock_quantity=0),
                Product(id=2, name="Shoes", source="local", stock_quantity=10),
                Product(id=3, name="Shoes", source="woocommerce", stock_quantity=10),
                Product(id=4, name="Hat", source="local", stock_quantity=11),
            ])
            session.flush()
            yield session
    finally:
        engine.dispose()


def test_includes_zero_and_threshold_and_preserves_product_identity(db):
    result = get_low_stock_products(db, LowStockArgs(threshold=10))

    assert [(row.id, row.stock_quantity) for row in result] == [
        (1, 0),
        (2, 10),
        (3, 10),
    ]
    assert [row.source for row in result[1:]] == ["local", "woocommerce"]


def test_limit_returns_the_lowest_stock_first(db):
    result = get_low_stock_products(db, LowStockArgs(threshold=11, limit=2))

    assert [row.id for row in result] == [1, 2]


def test_empty_result_when_no_product_matches(db):
    db.get(Product, 1).stock_quantity = 1
    db.flush()

    result = get_low_stock_products(db, LowStockArgs(threshold=0))

    assert result == []


@pytest.mark.parametrize("arguments", [
    {"threshold": -1},
    {"threshold": 10, "limit": 0},
    {"threshold": 10, "limit": 51},
    {"threshold": "10"},
    {"threshold": 10, "unexpected": True},
])
def test_rejects_invalid_arguments(arguments):
    with pytest.raises(ValidationError):
        LowStockArgs.model_validate(arguments)