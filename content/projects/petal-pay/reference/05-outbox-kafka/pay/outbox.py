"""
The transactional outbox.

record_event() saves an event in the SAME database transaction as the money
change, so the two are saved together or not at all. relay_outbox() later
publishes unpublished events in order and marks each one published only after
the bus accepted it: at-least-once delivery.
"""
from django.utils import timezone

from pay.events import EventBus
from pay.models import OutboxEvent

TOPIC = "pay.ledger"


def record_event(event_type: str, *, key: int | str, payload: dict) -> OutboxEvent:
    return OutboxEvent.objects.create(topic=TOPIC, key=str(key), event_type=event_type, payload=payload)


def message_for(event: OutboxEvent) -> dict:
    return {
        "event_id": str(event.event_id),
        "type": event.event_type,
        "occurred_at": event.created_at.isoformat(),
        "data": event.payload,
    }


def relay_outbox(bus: EventBus, *, batch_size: int = 100) -> int:
    """Publish waiting events, oldest first. If the bus fails, stop: the rest wait for the next run."""
    sent = 0
    for event in OutboxEvent.objects.filter(published_at__isnull=True).order_by("id")[:batch_size]:
        bus.publish(event.topic, event.key, message_for(event))
        event.published_at = timezone.now()
        event.save(update_fields=["published_at"])
        sent += 1
    return sent
