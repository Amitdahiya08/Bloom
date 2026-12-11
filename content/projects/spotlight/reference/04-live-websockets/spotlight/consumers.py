"""
A consumer is to a WebSocket what a view is to a request, except it lives as long
as the connection does. Each open dashboard joins its creator's group.
"""
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from spotlight.live import group_for


class LiveConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self) -> None:
        self.group = group_for(self.scope["url_route"]["kwargs"]["handle"])
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()

    async def disconnect(self, code: int) -> None:
        await self.channel_layer.group_discard(self.group, self.channel_name)

    async def live_event(self, event: dict) -> None:
        """Handles messages of type "live.event" sent to the group: forward the payload."""
        await self.send_json(event["payload"])
