from pydantic import BaseModel, Field

class OrderCreate(BaseModel):
    order_id: int = Field(gt=0)
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0)

    