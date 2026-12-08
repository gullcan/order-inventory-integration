import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models import Product
from app.services.operations_tools import LowStockArgs, get_low_stock_products

from unittest.mock import patch

from app.services.operations_dispatcher import (
    ToolCallError,
    execute_tool_call,
    get_low_stock_tool_definition,
)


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

def test_tool_definition_exposes_argument_contract():
    definition = get_low_stock_tool_definition()
    schema = definition["parameters"]

    assert definition["name"] == "get_low_stock_products"
    assert schema["required"] == ["threshold"]
    assert schema["additionalProperties"] is False
    assert schema["properties"]["threshold"]["minimum"] == 0
    assert schema["properties"]["limit"]["maximum"] == 50


def test_dispatcher_runs_the_tool_and_reports_applied_arguments(db):
    result = execute_tool_call(
        db,
        name="get_low_stock_products",
        arguments_json='{"threshold": 10, "limit": 2}',
    )

    assert result["threshold"] == 10
    assert result["limit"] == 2
    assert result["returned_count"] == 2
    assert [product["id"] for product in result["products"]] == [1, 2]


def test_dispatcher_applies_default_limit(db):
    result = execute_tool_call(
        db,
        name="get_low_stock_products",
        arguments_json='{"threshold": 0}',
    )

    assert result["limit"] == 10
    assert result["returned_count"] == 1
    assert result["products"][0]["stock_quantity"] == 0


@pytest.mark.parametrize(("name", "arguments_json"), [
    ("update_stock", '{"threshold": 10}'),
    ("get_low_stock_products", '{"threshold":'),
    ("get_low_stock_products", '{"threshold": 10, "limit": 51}'),
    ("get_low_stock_products", '{"threshold": 10, "update_stock": true}'),
    ("get_low_stock_products", '{}'),
])
def test_rejected_calls_never_execute_the_tool(db, name, arguments_json):
    with patch("app.services.operations_dispatcher.get_low_stock_products") as tool:
        with pytest.raises(ToolCallError):
            execute_tool_call(db, name=name, arguments_json=arguments_json)

        tool.assert_not_called()

def test_failed_event_tool_uses_the_failed_filter_and_requested_limit(db):
    from app.schemas import WebhookEventsPage

    with patch(
        "app.services.operations_tools.get_webhook_events_page",
        return_value=WebhookEventsPage(items=[], has_next=False),
    ) as query:
        result = execute_tool_call(
            db,
            name="get_failed_webhook_events",
            arguments_json='{"limit": 1}',
        )

    query.assert_called_once_with(db, status="failed", page=1, page_size=1)
    assert result == {
        "limit": 1,
        "returned_count": 0,
        "has_more": False,
        "events": [],
    }


@pytest.mark.parametrize("arguments_json", [
    '{"limit": 0}',
    '{"limit": 21}',
    '{"limit": 1, "status": "processed"}',
])
def test_invalid_failed_event_calls_do_not_execute(db, arguments_json):
    with patch("app.services.operations_dispatcher.get_failed_webhook_events") as tool:
        with pytest.raises(ToolCallError):
            execute_tool_call(
                db,
                name="get_failed_webhook_events",
                arguments_json=arguments_json,
            )

    tool.assert_not_called()