"""
Publishing live updates. Any code (a view, a Celery task) calls push(); every socket
in that creator's group receives the payload. This is pub/sub: the sender never
knows who, or how many, are listening.
"""
from typing import Any

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer


def group_for(handle: str) -> str:
    return f"creator.{handle}"


def push(handle: str, payload: dict[str, Any]) -> None:
    layer = get_channel_layer()
    async_to_sync(layer.group_send)(group_for(handle), {"type": "live.event", "payload": payload})
