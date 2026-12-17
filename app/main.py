from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.schemas import OrderCreate
from app.database import get_db
from app.services.order_service import process_order

from app.api.assistant import router as assistant_router
from app.api.webhooks import router as webhook_router

from app.api.dashboard import router as dashboard_router


app = FastAPI(
    title="Order Inventory Integration API",
    description="Order and inventory management service",
    version="0.3.0"
)
app.include_router(assistant_router)
app.include_router(webhook_router)
app.include_router(dashboard_router)


@app.get("/")
def root():
    return {
        "service": "Order Inventory Integration",
        "version": "0.3.0"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/ready")
def readiness(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Database unavailable") from exc
    return {"status": "ready"}


@app.post("/orders", status_code=201)
def create_order(
    order: OrderCreate,
    db: Session = Depends(get_db)
):
    return process_order(db, order)
