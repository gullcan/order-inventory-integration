from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session

from app.schemas import OrderCreate
from app.database import get_db
from app.services.order_service import process_order


app = FastAPI(
    title="Order Inventory Integration API",
    description="Order and inventory management service",
    version="0.2.0"
)


@app.get("/")
def root():
    return {
        "service": "Order Inventory Integration",
        "version": "0.2.0"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.post("/orders", status_code=201)
def create_order(
    order: OrderCreate,
    db: Session = Depends(get_db)
):
    return process_order(db, order)