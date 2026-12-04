from sqlalchemy.dialects.postgresql import insert

from app.database import SessionLocal
from app.models import WebhookEvent


def store_webhook_event(
    webhook_id: str,
    delivery_id: str,
    topic: str,
    resource_id: int,
    payload_sha256: str
):

    with SessionLocal.begin() as db:

        stmt = insert(WebhookEvent).values(
            webhook_id=webhook_id,
            delivery_id=delivery_id,
            topic=topic,
            resource_id=resource_id,
            payload_sha256=payload_sha256,
            status="pending"
        )

        stmt = stmt.on_conflict_do_nothing(
            constraint="uq_webhook_delivery"
        ).returning(WebhookEvent.id)

        event_id = db.execute(
            stmt
        ).scalar_one_or_none()

    return event_id