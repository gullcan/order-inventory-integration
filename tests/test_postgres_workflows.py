"""Run with RUN_POSTGRES_TESTS=1 against a PostgreSQL server allowing CREATE SCHEMA."""
import os
import base64
import hmac
import subprocess
import sys
from time import monotonic, sleep
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.orm import sessionmaker

from app import database
from app.database import engine
from app.main import app
from app.integrations.woocommerce_client import WooCommerceAPIError
from app.models import Order, Product, WebhookEvent
from app.schemas import OrderCreate
from app.services import event_processor, webhook_service, woocommerce_sync_service
from app.services.order_service import process_order


@pytest.fixture
def sessions(monkeypatch):
    if os.getenv("RUN_POSTGRES_TESTS") != "1":
        pytest.skip("Set RUN_POSTGRES_TESTS=1 to create a disposable PostgreSQL schema")
    schema = "test_inventory_" + uuid4().hex
    with engine.begin() as db:
        db.execute(text(f"CREATE SCHEMA {schema}"))
    isolated = create_engine(engine.url, connect_args={"options": f"-csearch_path={schema}"})
    try:
        monkeypatch.setattr(database, "engine", isolated)
        command.upgrade(Config("alembic.ini"), "head")
        factory = sessionmaker(isolated)
        monkeypatch.setattr(event_processor, "SessionLocal", factory)
        monkeypatch.setattr(webhook_service, "SessionLocal", factory)
        yield factory
    finally:
        isolated.dispose()
        with engine.begin() as db:
            db.execute(text(f"DROP SCHEMA {schema} CASCADE"))


@pytest.mark.parametrize("order_ids,stock", [((11, 12), 1), ((11, 11), 2)])
def test_racing_orders_commit_once(sessions, order_ids, stock):
    with sessions.begin() as db:
        product = Product(name="Race fixture", stock_quantity=stock)
        db.add(product)
        db.flush()
        product_id = product.id

    gate = Barrier(2)

    def place(order_id):
        with sessions() as db:
            gate.wait(timeout=5)
            try:
                process_order(db, OrderCreate(order_id=order_id, product_id=product_id, quantity=1))
                return 201
            except HTTPException as error:
                return error.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(place, order_ids)) == [201, 409]
    with sessions() as db:
        assert db.get(Product, product_id).stock_quantity == stock - 1
        assert db.scalar(select(func.count()).select_from(Order)) == 1


def test_duplicate_delivery_retry_and_worker_rollback(sessions, monkeypatch):
    delivery = ("42", "unique-delivery", "order.updated", 10, "0" * 64)
    event_id = webhook_service.store_webhook_event(*delivery)
    assert webhook_service.store_webhook_event(*delivery) is None

    def interrupt(**kwargs):
        raise KeyboardInterrupt

    monkeypatch.setattr(event_processor, "synchronize_woocommerce", interrupt)
    with pytest.raises(KeyboardInterrupt):
        event_processor.process_next_event()
    with sessions() as db:
        event = db.get(WebhookEvent, event_id)
        assert (event.status, event.attempt_count) == ("pending", 0)

    def unavailable(**kwargs):
        raise WooCommerceAPIError("Offline")

    monkeypatch.setattr(event_processor, "synchronize_woocommerce", unavailable)
    assert event_processor.process_next_event()
    with sessions.begin() as db:
        event = db.get(WebhookEvent, event_id)
        assert (event.status, event.attempt_count, event.last_error) == ("pending", 1, "WooCommerceAPIError")
        assert event.next_attempt_at > event.received_at
        event.next_attempt_at = datetime.now(timezone.utc) - timedelta(seconds=1)

    monkeypatch.setattr(event_processor, "synchronize_woocommerce", lambda **kwargs: None)
    assert event_processor.process_next_event()
    with sessions() as db:
        event = db.get(WebhookEvent, event_id)
        assert (event.status, event.attempt_count, event.last_error) == ("processed", 2, None)
    assert not event_processor.process_next_event()


def test_forced_worker_exit_releases_event_lock(sessions, monkeypatch, tmp_path):
    event_id = webhook_service.store_webhook_event("test", "kill", "order.updated", 10, "1" * 64)
    with sessions() as db:
        schema = db.scalar(text("SELECT current_schema()"))
    assert schema.startswith("test_inventory_")
    marker = tmp_path / "worker-claimed"
    program = """
import sys
import time
from pathlib import Path
from app.services import event_processor

def wait_after_claim(**kwargs):
    Path(sys.argv[1]).touch()
    time.sleep(60)

event_processor.synchronize_woocommerce = wait_after_claim
event_processor.process_next_event()
"""
    worker = subprocess.Popen(
        [sys.executable, "-c", program, str(marker)],
        env={**os.environ, "PGOPTIONS": f"-csearch_path={schema}"},
    )
    try:
        deadline = monotonic() + 15
        while not marker.exists() and worker.poll() is None and monotonic() < deadline:
            sleep(0.05)
        assert marker.exists(), "Worker did not reach synchronization"
        assert not event_processor.process_next_event()  # SKIP LOCKED
    finally:
        worker.kill()
        worker.wait(timeout=10)
    monkeypatch.setattr(event_processor, "synchronize_woocommerce", lambda **kwargs: None)
    # PostgreSQL can observe the disconnect shortly after the OS reaps the process.
    deadline = monotonic() + 5
    while not event_processor.process_next_event():
        assert monotonic() < deadline
        sleep(0.05)
    with sessions() as db:
        event = db.get(WebhookEvent, event_id)
        assert (event.status, event.attempt_count) == ("processed", 1)


@pytest.mark.parametrize("live_store", [False, True], ids=["fixture", "live-sandbox"])
def test_signed_delivery_reaches_dashboard(sessions, monkeypatch, live_store):
    if live_store and os.getenv("RUN_LIVE_WOO_TESTS") != "1":
        pytest.skip("Set RUN_LIVE_WOO_TESTS=1 to read the configured WooCommerce sandbox")
    class Store:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def get_products(self):
            return [{"id": 10, "name": "Sample", "sku": "TEST-10", "type": "simple",
                     "manage_stock": True, "stock_quantity": 3}]

        def get_orders(self):
            return []

    if not live_store:
        monkeypatch.setattr(woocommerce_sync_service, "WooCommerceClient", Store)
    monkeypatch.setattr(woocommerce_sync_service, "SessionLocal", sessions)
    monkeypatch.setenv("WC_WEBHOOK_SECRET", "test-signing-key")

    def session():
        with sessions() as db:
            yield db

    monkeypatch.setitem(app.dependency_overrides, database.get_db, session)
    payload = b'{"id":10}'
    signature = base64.b64encode(hmac.digest(b"test-signing-key", payload, "sha256")).decode()
    headers = {"X-WC-Webhook-ID": "1", "X-WC-Webhook-Delivery-ID": "test-delivery",
               "X-WC-Webhook-Topic": "product.updated", "X-WC-Webhook-Signature": signature}
    with TestClient(app) as client:
        endpoint = "/webhooks/woocommerce"
        assert client.post(endpoint, content=b'{"id":11}', headers=headers).status_code == 401
        accepted = client.post(endpoint, content=payload, headers=headers)
        assert accepted.status_code == 202
        assert accepted.json()["status"] == "accepted"
        assert client.post(endpoint, content=payload, headers=headers).json()["status"] == "duplicate"
        assert event_processor.process_next_event()
        assert not event_processor.process_next_event()
        run, = client.get("/dashboard/sync-runs").json()
        assert run["webhook_event_id"] == accepted.json()["event_id"]
        assert (run["trigger"], run["status"]) == ("webhook", "succeeded")
        summary = client.get("/dashboard/summary").json()
        assert summary["processed_events"] == summary["total_events"] == 1
        assert summary["total_products"] == run["products_synchronized"] > 0
        assert summary["total_orders"] == run["orders_synchronized"]
