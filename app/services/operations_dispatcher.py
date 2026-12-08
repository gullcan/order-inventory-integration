from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.services.operations_tools import LowStockArgs, get_low_stock_products


LOW_STOCK_TOOL_NAME = "get_low_stock_products"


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


class ToolCallError(ValueError):
    """A tool request was rejected before execution."""


def execute_tool_call(
    db: Session,
    *,
    name: str,
    arguments_json: str,
) -> dict:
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