"""WebSocket URLs, the urls.py of Channels."""
from django.urls import path

from spotlight.consumers import LiveConsumer

websocket_urlpatterns = [
    path("ws/spotlight/<slug:handle>/", LiveConsumer.as_asgi()),
]
