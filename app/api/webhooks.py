import os
import json
import hashlib

from fastapi import APIRouter, Request, HTTPException
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool

from app.integrations.woocommerce_webhook import (
    verify_webhook_signature
)

from app.services.webhook_service import (
    store_webhook_event
)

import re

from fastapi.responses import JSONResponse

router = APIRouter(
    prefix="/webhooks",
    tags=["Webhooks"]
)

ALLOWED_TOPICS = {
    "order.created",
    "order.updated",
    "product.created",
    "product.updated"
}

MAX_PAYLOAD_SIZE = 1024 * 1024


@router.post("/woocommerce", status_code=202)
async def receive_woocommerce_webhook(
    request: Request
):

    secret = os.getenv("WC_WEBHOOK_SECRET")

    if not secret:
        raise HTTPException(
            status_code=503,
            detail="Webhook receiver not configured"
        )

    buffer = bytearray()

    async for chunk in request.stream():

        if len(buffer) + len(chunk) > MAX_PAYLOAD_SIZE:
            raise HTTPException(
                status_code=413,
                detail="Payload too large"
            )

        buffer.extend(chunk)

    payload = bytes(buffer)

    signature = request.headers.get(
        "X-WC-Webhook-Signature", ""
    )

    allow_ping = (
    os.getenv("WC_ALLOW_UNSIGNED_PING", "false")
    .lower() == "true"
    )

    if (
        allow_ping
        and not signature
        and not request.headers.get("X-WC-Webhook-Topic")
        and not request.headers.get("X-WC-Webhook-Delivery-ID")
        and re.fullmatch(
            rb"webhook_id=[1-9][0-9]{0,19}",
            payload
        )
    ):

        return JSONResponse(
            status_code=200,
            content={"status": "ping_received"}
        )

    if not verify_webhook_signature(
        payload,
        signature,
        secret
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid webhook signature"
        )

    topic = request.headers.get(
        "X-WC-Webhook-Topic", ""
    )

    webhook_id = request.headers.get(
        "X-WC-Webhook-ID", ""
    )

    delivery_id = request.headers.get(
        "X-WC-Webhook-Delivery-ID", ""
    )

    if topic not in ALLOWED_TOPICS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported webhook topic"
        )

    if (
        not webhook_id
        or not delivery_id
        or len(webhook_id) > 100
        or len(delivery_id) > 100
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid webhook metadata"
        )

    try:
        data = json.loads(payload)

    except (ValueError, UnicodeError):
        raise HTTPException(
            status_code=400,
            detail="Invalid JSON payload"
        ) from None

    if not isinstance(data, dict):
        raise HTTPException(
            status_code=400,
            detail="Invalid webhook payload"
        )

    resource_id = data.get("id")

    if (
        type(resource_id) is not int
        or not 0 < resource_id <= 9223372036854775807
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid resource ID"
        )

    payload_hash = hashlib.sha256(
        payload
    ).hexdigest()

    try:
        event_id = await run_in_threadpool(
            store_webhook_event,
            webhook_id,
            delivery_id,
            topic,
            resource_id,
            payload_hash
        )

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Event storage unavailable"
        ) from None

    if event_id is None:
        return {
            "status": "duplicate"
        }

    return {
        "status": "accepted",
        "event_id": event_id
    }