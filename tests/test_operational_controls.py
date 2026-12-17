from collections import deque

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.api import assistant, dashboard
from app.database import get_db
from app.main import app

client = TestClient(app)


def test_manual_sync_requires_operator(monkeypatch):
    monkeypatch.delenv("SYNC_OPERATOR_TOKEN", raising=False)
    assert client.post("/dashboard/sync-runs").status_code == 503
    monkeypatch.setenv("SYNC_OPERATOR_TOKEN", "fixture-only")
    assert client.post("/dashboard/sync-runs").status_code == 403
    calls = []
    monkeypatch.setattr(dashboard, "synchronize_woocommerce", lambda: calls.append(1) or {"status": "success"})
    response = client.post("/dashboard/sync-runs", headers={"X-Sync-Token": "fixture-only"})
    assert response.json() == {"status": "success"}
    assert calls == [1]


def test_assistant_rate_limit_expires(monkeypatch):
    time = [60]
    monkeypatch.setattr(assistant, "monotonic", lambda: time[0])
    monkeypatch.setattr(assistant, "_recent_queries", deque([60] * 20))
    monkeypatch.setattr(assistant, "answer_question", lambda question: assistant.AssistantReply(
        answer="Which threshold?", tool_name=None, references=[]
    ))
    assert client.post("/assistant/query", json={"question": "Low stock?"}).status_code == 429
    time[0] += 60
    assert client.post("/assistant/query", json={"question": "Low stock?"}).status_code == 200


def test_readiness_reports_database_failure():
    class Offline:
        def execute(self, statement):
            raise OperationalError("connection failed", {}, Exception("offline"))

    app.dependency_overrides[get_db] = Offline
    try:
        assert client.get("/ready").status_code == 503
        assert client.get("/health").status_code == 200
    finally:
        del app.dependency_overrides[get_db]
