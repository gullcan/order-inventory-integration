from pydantic import BaseModel, Field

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