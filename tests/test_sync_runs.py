"""Exercise run transactions without touching the development database."""

import pytest
from sqlalchemy import Integer, MetaData, create_engine, event, select, text
from sqlalchemy.orm import sessionmaker

from app.api.dashboard import dashboard_sync_runs
from app.models import SyncRun
from app.services import woocommerce_sync_service as sync


@pytest.fixture
def sessions(monkeypatch):
    engine = create_engine("sqlite://")

    @event.listens_for(engine, "connect")
    def simulate_available_lock(connection, _):
        connection.create_function("pg_try_advisory_xact_lock", 2, lambda *_: 1)

    metadata = MetaData()
    table = SyncRun.__table__.to_metadata(metadata)
    # SQLite uses INTEGER PRIMARY KEY for generated row IDs.
    table.c.id.type = Integer()
    metadata.create_all(engine)
    factory = sessionmaker(engine)
    monkeypatch.setattr(sync, "SessionLocal", factory)
    yield factory
    engine.dispose()


def test_manual_success_records_zero_counts(sessions, monkeypatch):
    class EmptyWooStore:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def get_products(self):
            return []

        def get_orders(self):
            return []

    monkeypatch.setattr(sync, "WooCommerceClient", EmptyWooStore)
    result = sync.synchronize_woocommerce()
    assert result["status"] == "success"
    with sessions() as db:
        run, = dashboard_sync_runs(db)
        assert (run.trigger, run.status) == ("manual", "succeeded")
        assert run.finished_at and run.webhook_event_id is None
        assert (run.products_synchronized, run.orders_synchronized, run.order_items_synchronized) == (0, 0, 0)
        assert run.error_type is None


def test_webhook_failure_rolls_back_writes_and_propagates(sessions, monkeypatch):
    with sessions.begin() as db:
        db.execute(text("CREATE TABLE sync_probe (value INTEGER)"))

    def fail_after_write(db):
        db.execute(text("INSERT INTO sync_probe VALUES (1)"))
        raise sync.SyncError("controlled failure")

    monkeypatch.setattr(sync, "_synchronize_in_transaction", fail_after_write)
    with pytest.raises(sync.SyncError, match="controlled failure"):
        sync.synchronize_woocommerce(webhook_event_id=42)

    with sessions() as db:
        assert db.scalar(text("SELECT COUNT(*) FROM sync_probe")) == 0
        run = db.scalars(select(SyncRun)).one()
        assert (run.trigger, run.webhook_event_id, run.status) == ("webhook", 42, "failed")
        assert run.error_type == "SyncError" and run.finished_at
        assert (run.products_synchronized, run.orders_synchronized, run.order_items_synchronized) == (None, None, None)


def test_dashboard_history_limit_and_order(sessions):
    with sessions.begin() as db:
        assert dashboard_sync_runs(db) == []
        db.add_all(SyncRun(trigger="manual", status="started") for _ in range(21))
    with sessions() as db:
        assert [run.id for run in dashboard_sync_runs(db)] == list(range(21, 1, -1))
