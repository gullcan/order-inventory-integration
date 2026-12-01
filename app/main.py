from fastapi import FastAPI
from app.schemas import OrderCreate

app = FastAPI(
    title="Order Inventory Integration API",
    description="Order and inventory management service",
    version="0.1.0"
)


@app.get("/")
def root():
    return {
        "service": "Order Inventory Integration",
        "version": "0.1.0"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }

@app.post("/orders", status_code=201)
def create_order(order: OrderCreate):
    
    return {
        "message": "Order received",
        "order": order.model_dump()
    }
