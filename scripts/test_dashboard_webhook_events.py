from datetime import datetime

import requests


BASE_URL = "http://127.0.0.1:8000/dashboard/webhook-events"


def fetch(**params):
    response = requests.get(BASE_URL, params=params, timeout=10)
    response.raise_for_status()
    return response.json()


def main():
    first = fetch(page=1, page_size=1)
    assert isinstance(first["has_next"], bool), first
    assert len(first["items"]) == 1, "At least one stored webhook event is required"

    event = first["items"][0]
    assert event["id"].isdigit() and event["resource_id"].isdigit(), event
    assert event["attempt_count"] >= 0, event
    assert datetime.fromisoformat(event["received_at"]).tzinfo is not None
    print("PASS: stored event includes identifiers and processing metadata")

    if first["has_next"]:
        second = fetch(page=2, page_size=1)
        assert len(second["items"]) == 1, second
        assert second["items"][0]["id"] != event["id"], second
        print("PASS: pagination returns distinct events")
    else:
        print("SKIP: pagination needs at least two stored events")

    for status in ("pending", "processed", "failed"):
        result = fetch(status=status, page_size=100)
        if status == event["status"]:
            assert result["items"], result
        for row in result["items"]:
            assert row["status"] == status, row
            assert (row["next_attempt_at"] is not None) == (status == "pending"), row
    print("PASS: status filters and next-attempt visibility")

    empty = fetch(page=1_000_000, page_size=100)
    assert empty == {"items": [], "has_next": False}, empty
    print("PASS: out-of-range result page is empty")

    for params in ({"status": "unknown"}, {"page": 0}, {"page_size": 101}):
        response = requests.get(BASE_URL, params=params, timeout=10)
        assert response.status_code == 422, (params, response.status_code)
    print("PASS: invalid parameters return HTTP 422")


if __name__ == "__main__":
    main()
