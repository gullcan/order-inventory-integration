from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.services.operations_tools import (
    FailedWebhookArgs,
    LowStockArgs,
    get_failed_webhook_events,
    get_low_stock_products,
    HistoryArgs, RecentArgs, WindowArgs,
    get_product_stock_history, get_stock_decreases, get_order_summary, get_pending_orders, get_sync_status,
)


LOW_STOCK_TOOL_NAME = "get_low_stock_products"

FAILED_WEBHOOK_TOOL_NAME = "get_failed_webhook_events"

REPORT_TOOLS = {
    "get_product_stock_history": (HistoryArgs, get_product_stock_history,
                                  "Recent observations for one internal product ID, newest first. Null previous quantity means first observation."),
    "get_stock_decreases": (WindowArgs, get_stock_decreases,
                            "Recorded individual stock decreases within the last N days, newest first. These are changes, not net sales."),
    "get_order_summary": (WindowArgs, get_order_summary,
                          "Count orders created within the last N days, grouped by source and current status."),
    "get_pending_orders": (WindowArgs, get_pending_orders,
                           "List orders currently pending created at least N days ago, oldest first. Age measures time since creation."),
    "get_sync_status": (RecentArgs, get_sync_status, "Latest synchronization attempts and recorded outcomes, newest first."),
}


def tool_definitions() -> list[dict]:
    return [get_low_stock_tool_definition(), get_failed_webhook_tool_definition(), *[
        {"name": name, "description": description, "parameters": schema.model_json_schema()}
        for name, (schema, _, description) in REPORT_TOOLS.items()
    ]]


def get_low_stock_tool_definition() -> dict:
    return {
        "name": LOW_STOCK_TOOL_NAME,
        "description": (
            "List products in the local inventory snapshot whose stock quantity "
            "is at or below the given threshold, lowest stock first. "
            "Use the threshold specified by the user."
        ),
        "parameters": LowStockArgs.model_json_schema(),
    }

def get_failed_webhook_tool_definition() -> dict:
    return {
        "name": FAILED_WEBHOOK_TOOL_NAME,
        "description": (
            "List the most recent failed webhook events in the local event inbox. "
            "Use for questions about failed deliveries already recorded in the inbox, "
            "worker attempt counts, or recorded error types. "
            "A recorded error type alone cannot establish the root cause."
        ),
        "parameters": FailedWebhookArgs.model_json_schema(),
    }

class ToolCallError(ValueError):
    """A tool request was rejected before execution."""


def execute_tool_call(
    db: Session,
    *,
    name: str,
    arguments_json: str,
) -> dict:
    if name in REPORT_TOOLS:
        schema, query, _ = REPORT_TOOLS[name]
        try:
            args = schema.model_validate_json(arguments_json)
        except ValidationError as exc:
            raise ToolCallError("Invalid report arguments") from exc
        return query(db, args)
    if name == FAILED_WEBHOOK_TOOL_NAME:
        try:
            webhook_args = FailedWebhookArgs.model_validate_json(arguments_json)
        except ValidationError as exc:
            raise ToolCallError("Invalid failed-webhook tool arguments") from exc

        return get_failed_webhook_events(db, webhook_args)
    if name != LOW_STOCK_TOOL_NAME:
        raise ToolCallError("Unknown operations tool")

    try:
        args = LowStockArgs.model_validate_json(arguments_json)
    except ValidationError as exc:
        raise ToolCallError("Invalid low-stock tool arguments") from exc

    products = get_low_stock_products(db, args)

    return {
        "threshold": args.threshold,
        "limit": args.limit,
        "returned_count": len(products),
        "products": [product.model_dump(mode="json") for product in products],
    }
