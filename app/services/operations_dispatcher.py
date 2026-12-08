from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.services.operations_tools import (
    FailedWebhookArgs,
    LowStockArgs,
    get_failed_webhook_events,
    get_low_stock_products,
)


LOW_STOCK_TOOL_NAME = "get_low_stock_products"

FAILED_WEBHOOK_TOOL_NAME = "get_failed_webhook_events"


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