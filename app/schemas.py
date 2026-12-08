from pydantic import BaseModel, ConfigDict, Field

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