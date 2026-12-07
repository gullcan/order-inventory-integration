from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models import Product, Order, WebhookEvent
from app.schemas import DashboardSummary


def get_dashboard_summary(
    db: Session
) -> DashboardSummary:

    stmt = select(

        select(func.count())
        .select_from(Product)
        .scalar_subquery()
        .label("total_products"),

        select(func.count())
        .select_from(Order)
        .scalar_subquery()
        .label("total_orders"),

        select(func.count())
        .select_from(WebhookEvent)
        .scalar_subquery()
        .label("total_events"),

        select(func.count())
        .select_from(WebhookEvent)
        .where(WebhookEvent.status == "processed")
        .scalar_subquery()
        .label("processed_events"),

        select(func.count())
        .select_from(WebhookEvent)
        .where(WebhookEvent.status == "pending")
        .scalar_subquery()
        .label("pending_events"),

        select(func.count())
        .select_from(WebhookEvent)
        .where(WebhookEvent.status == "failed")
        .scalar_subquery()
        .label("failed_events")
    )

    result = db.execute(stmt).mappings().one()

    return DashboardSummary.model_validate(
        dict(result)
    )