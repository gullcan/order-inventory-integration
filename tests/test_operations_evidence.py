from app.services.operations_evidence import WebhookReference, get_webhook_references


def test_references_preserve_event_to_resource_mapping():
    result = {
        "events": [
            {"event_id": "10", "topic": "order.updated", "resource_id": "20"},
            {"event_id": "12", "topic": "order.updated", "resource_id": "20"},
        ]
    }

    references = get_webhook_references("get_failed_webhook_events", result)

    assert references == [
        WebhookReference(event_id="10", topic="order.updated", resource_id="20"),
        WebhookReference(event_id="12", topic="order.updated", resource_id="20"),
    ]


def test_empty_event_result_has_no_references():
    assert get_webhook_references("get_failed_webhook_events", {"events": []}) == []


def test_inventory_result_has_no_webhook_references():
    assert get_webhook_references("get_low_stock_products", {"products": []}) == []