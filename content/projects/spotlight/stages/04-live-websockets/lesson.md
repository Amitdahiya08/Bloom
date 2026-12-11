---
title: Live updates over WebSockets
summary: Instead of the browser asking "anything new?" every few seconds, the server pushes the news the moment it happens. Django Channels, consumers, groups and a channel layer.
minutes: 9
---

## Why this matters

Mina keeps her dashboard open while a reel takes off. She wants the like to appear the instant it happens, and her followers want "Mina just posted" without pulling to refresh. HTTP cannot do this on its own: the browser asks, the server answers, the connection is done. The server has no way to speak first. Live comments, live scores, chat, typing indicators and live dashboards all need a connection that stays open so the server can push, and on the web that connection is a **WebSocket**.

## The idea

**Polling** means the browser asks every few seconds. It is simple, but almost every request comes back empty, and updates arrive late by up to the interval. **Long polling** holds each request open until there is news, then the browser asks again. A **WebSocket** starts as an HTTP request that asks to "upgrade", then stays open as a two-way channel: either side can send a message at any time, with a few bytes of overhead instead of full HTTP headers. (**Server-Sent Events** are a lighter, one-way option worth naming too.)

**ASGI vs WSGI.** Django's classic interface, WSGI, handles one request and returns one response. Holding thousands of open connections needs **ASGI**, its asynchronous successor. **Django Channels** adds WebSockets to Django on top of ASGI. Your studio already has `studio/asgi.py`; you will route `"http"` to Django as before and `"websocket"` to your consumers. A server that speaks ASGI, **Daphne** (installed with Spotlight), runs it. `runserver` stays exactly as it was for every other app.

**Consumers** are to WebSockets what views are to HTTP, but they live as long as the connection: `connect()` when the socket opens, a handler per message type, `disconnect()` when it closes. `AsyncJsonWebsocketConsumer` sends and receives JSON.

**Pub/sub with groups.** Mina may have the dashboard open on her phone and her laptop. Each open socket has a **channel name** (its address). A **group** is a named set of channels: each dashboard joins the group `creator.mina`. To notify Mina you **publish** one message to the group, and every **subscriber** gets it. The sender never knows who, or how many, are listening. That is **pub/sub** (publish/subscribe).

```mermaid
flowchart LR
    T[Celery task] -->|group_send creator.mina| L[(Channel layer)]
    L --> C1[Consumer: Mina's phone]
    L --> C2[Consumer: Mina's laptop]
    C1 -->|send_json| P[Browser]
    C2 -->|send_json| Q[Browser]
```

The **channel layer** carries those messages. The local version, `InMemoryChannelLayer`, works inside one process, which is all your machine and Bloom's checks need. With several web servers and Celery workers on different machines, a like processed by a worker must reach a socket held by web server 3, so production uses `RedisChannelLayer`: Redis pub/sub connects them all. A setting picks one, just like `get_redis()`.

A message sent to a group has a `"type"`, such as `"live.event"`. Channels turns the dot into an underscore and calls the consumer's `live_event(self, event)` method.

**Sync meets async.** Consumers are `async`; your services and Celery tasks are ordinary sync code. `async_to_sync(layer.group_send)(...)` lets sync code call the async channel layer.

**Delivery.** Live messages are best-effort: if a phone is offline, it misses the push. That is why Spotlight still stores notifications in the database; the socket is the fast path, the database is the truth.

## See it in code

A boba shop's kitchen screen (not your project) shows new orders as they arrive:

```python
# boba/consumers.py
from channels.generic.websocket import AsyncJsonWebsocketConsumer


class KitchenConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        await self.channel_layer.group_add("kitchen", self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        await self.channel_layer.group_discard("kitchen", self.channel_name)

    async def order_created(self, event):          # handles type "order.created"
        await self.send_json(event["order"])
```

```python
# anywhere in sync code, for example after an order is saved
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

order = {"id": 12, "drink": "Taro"}
async_to_sync(get_channel_layer().group_send)("kitchen", {"type": "order.created", "order": order})
```

Every open kitchen screen receives `{"id": 12, "drink": "Taro"}` instantly. In a browser, receiving is three lines of JavaScript: `new WebSocket(url)`, then `ws.onmessage = (e) => console.log(e.data)`.

## Clean code corner

**Hide the plumbing behind a verb.** Services should say *what* they want ("push this to Mina"), not *how* (channel layers, group names, `async_to_sync`).

```python
# Before: every caller repeats the plumbing
async_to_sync(get_channel_layer().group_send)(f"creator.{handle}", {"type": "live.event", "payload": data})

# After
live.push(handle, data)
```

> [!CLEAN]
> Wrap infrastructure in a small module with names from your domain.

## Interview corner

> [!INTERVIEW]
> "For live updates I use WebSockets through Django Channels: each client's consumer joins a group per user, any process publishes to that group through a Redis channel layer, so it scales across servers, and the database stays the source of truth if a push is missed."

- WebSockets vs polling vs long polling vs Server-Sent Events: when would you pick each?
- How do WebSockets work when you have ten web servers behind a load balancer?
- What happens to a live update when the user is offline?

## Remember

- WebSockets keep one connection open in both directions; the server can push.
- ASGI serves long-lived connections; `studio/asgi.py` routes `"websocket"` to consumers.
- A consumer joins a group on connect and leaves on disconnect; `group_send` is pub/sub.
- The channel layer carries messages: in-memory locally, Redis across processes.
- Message `"type": "live.event"` calls the consumer's `live_event` method; sync code uses `async_to_sync`.
