from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.operations_assistant import AssistantRun, AssistantUnavailable
from app.services.operations_dispatcher import ToolCallError


client = TestClient(app)


def test_query_only_exposes_public_fields():
    ref = {"event_id": "10", "topic": "order.updated", "resource_id": "20"}
    run = AssistantRun(
        answer="Five attempts recorded.",
        tool_name="get_failed_webhook_events",
        references=[ref],
        arguments_json='{"limit": 1}',
        tool_result={"events": [ref]},
    )
    with patch("app.api.assistant.answer_question", return_value=run) as service:
        response = client.post("/assistant/query", json={"question": " Latest error? "})
    service.assert_called_once_with("Latest error?")
    assert response.status_code == 200
    assert response.json() == {
        "answer": run.answer,
        "tool_name": run.tool_name,
        "references": [ref],
    }


def test_clarification_is_success():
    run = AssistantRun(answer="Which threshold?", tool_name=None, references=[])
    with patch("app.api.assistant.answer_question", return_value=run):
        response = client.post("/assistant/query", json={"question": "Low stock?"})
    assert response.status_code == 200
    assert response.json() == {"answer": run.answer, "tool_name": None, "references": []}


@pytest.mark.parametrize("body", [
    {"question": "   "},
    {"question": "x" * 1001},
    {"question": "Latest error?", "tool_name": "update_stock"},
])
def test_invalid_body_is_rejected_before_execution(body):
    with patch("app.api.assistant.answer_question") as service:
        response = client.post("/assistant/query", json=body)
    assert response.status_code == 422
    service.assert_not_called()


@pytest.mark.parametrize(("error", "status"), [
    (AssistantUnavailable("private diagnostic"), 503),
    (ToolCallError("private diagnostic"), 502),
])
def test_http_error_does_not_expose_private_diagnostic(error, status):
    with patch("app.api.assistant.answer_question", side_effect=error):
        response = client.post("/assistant/query", json={"question": "Latest error?"})
    assert response.status_code == status
    assert "private diagnostic" not in response.text

def test_query_runs_tool_and_links_the_same_call_to_the_final_answer(monkeypatch):
    import json
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from app.models import WebhookEvent
    from app.services import operations_assistant as assistant

    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    factory = sessionmaker(engine)
    try:
        WebhookEvent.__table__.create(engine)
        with factory.begin() as db:
            db.add(WebhookEvent(
                id=41, webhook_id="fixture", delivery_id="fixture-1",
                topic="order.updated", resource_id=73, payload_sha256="0" * 64,
                status="failed", attempt_count=5, last_error="ExampleError",
            ))

        def model_reply(_key, payload):
            if "tools" in payload:
                return {"tool_calls": [{
                    "id": "call_example", "type": "function",
                    "function": {"name": "get_failed_webhook_events", "arguments": '{"limit":1}'},
                }]}
            tool_message = payload["messages"][-1]
            assert tool_message["tool_call_id"] == "call_example"
            event, = json.loads(tool_message["content"])["events"]
            assert event["event_id"] == "41" and event["attempt_count"] == 5
            return {"content": "Five attempts recorded."}

        monkeypatch.setattr(assistant, "SessionLocal", factory)
        monkeypatch.setattr(assistant, "get_api_key", lambda: "fixture")
        monkeypatch.setattr(assistant, "request_message", model_reply)
        response = client.post("/assistant/query", json={"question": "Latest failed event?"})
        assert response.status_code == 200
        assert response.json() == {
            "answer": "Five attempts recorded.",
            "tool_name": "get_failed_webhook_events",
            "references": [{"event_id": "41", "topic": "order.updated", "resource_id": "73"}],
        }
    finally:
        engine.dispose()
