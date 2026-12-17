import logging

from datetime import datetime, timezone, timedelta

from pydantic import ValidationError
from sqlalchemy import select, func
from sqlalchemy.exc import SQLAlchemyError

from app.database import SessionLocal
from app.models import WebhookEvent

from app.integrations.woocommerce_client import (
    WooCommerceAPIError
)

from app.services.woocommerce_sync_service import (
    synchronize_woocommerce,
    SyncError
)

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 5
BASE_RETRY_SECONDS = 5

def process_next_event() -> bool:

    with SessionLocal.begin() as db:

        stmt = (
            select(WebhookEvent)
            .where(
                WebhookEvent.status == "pending",
                WebhookEvent.next_attempt_at <= func.now()
            )
            .order_by(
                WebhookEvent.next_attempt_at,
                WebhookEvent.id
            )
            .limit(1)
            .with_for_update(skip_locked=True)
        )

        event = db.scalar(stmt)

        if event is None:
            return False

        event_id = event.id

        event.attempt_count += 1

        try:

            synchronize_woocommerce(webhook_event_id=event_id)

        except (
            WooCommerceAPIError,
            SyncError,
            ValidationError,
            SQLAlchemyError,
            KeyError
        ) as exc:

            event.last_error = type(exc).__name__

            if event.attempt_count >= MAX_ATTEMPTS:

                event.status = "failed"

            else:

                delay = BASE_RETRY_SECONDS * (
                    2 ** (event.attempt_count - 1)
                )

                event.next_attempt_at = (
                    datetime.now(timezone.utc)
                    + timedelta(seconds=delay)
                )

        else:

            event.status = "processed"

            event.processed_at = datetime.now(
                timezone.utc
            )

            event.last_error = None

        final_status = event.status
        attempts = event.attempt_count
        error_type = event.last_error

    logger.info(
        "event_id=%s status=%s attempts=%s error=%s",
        event_id,
        final_status,
        attempts,
        error_type
    )

    return True
