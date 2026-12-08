from dataclasses import dataclass

from app.services.operations_dispatcher import FAILED_WEBHOOK_TOOL_NAME


@dataclass(frozen=True)
class WebhookReference:
    event_id: str
    topic: str
    resource_id: str


def get_webhook_references(
    tool_name: str,
    result: dict,
) -> list[WebhookReference]:
    if tool_name != FAILED_WEBHOOK_TOOL_NAME:
        return []

    return [
        WebhookReference(
            event_id=event["event_id"],
            topic=event["topic"],
            resource_id=event["resource_id"],
        )
        for event in result["events"]
    ]