"""
The event bus: where Petal Pay announces what happened ("transfer.completed").

Everything depends on the EventBus interface. InMemoryBus keeps messages in a
list (the default, and what the checks use). KafkaBus sends them to a real Kafka
broker with kafka-python. Settings decide which one get_bus() returns.
"""
import json
from dataclasses import dataclass
from typing import Protocol

from django.conf import settings


@dataclass(frozen=True)
class Message:
    topic: str
    key: str
    value: dict


class EventBus(Protocol):
    def publish(self, topic: str, key: str, value: dict) -> None:
        """Deliver one message, or raise. Returning means the bus has it."""
        ...


class InMemoryBus:
    def __init__(self) -> None:
        self.messages: list[Message] = []

    def publish(self, topic: str, key: str, value: dict) -> None:
        self.messages.append(Message(topic, key, value))


class KafkaBus:
    """Publishes to Kafka. Connects on the first publish, so creating it never needs a broker."""

    def __init__(self, bootstrap_servers: str) -> None:
        self.bootstrap_servers = bootstrap_servers
        self._producer = None

    def producer(self):
        if self._producer is None:
            from kafka import KafkaProducer  # imported here: only a real Kafka run needs it

            self._producer = KafkaProducer(
                bootstrap_servers=self.bootstrap_servers,
                acks="all",
                key_serializer=str.encode,
                value_serializer=lambda value: json.dumps(value).encode(),
            )
        return self._producer

    def publish(self, topic: str, key: str, value: dict) -> None:
        # .get() waits until Kafka confirms it stored the message (or raises).
        self.producer().send(topic, key=key, value=value).get(timeout=10)


_memory_bus = InMemoryBus()


def get_bus() -> EventBus:
    if settings.PAY_EVENT_BUS == "kafka":
        return KafkaBus(settings.PAY_KAFKA_SERVERS)
    return _memory_bus
