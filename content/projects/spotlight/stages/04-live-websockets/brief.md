## What you will build

Live updates. A creator's dashboard opens a WebSocket to `/ws/spotlight/<handle>/` and joins that creator's group. When one of her posts gets a view or a like, she sees it live; when someone she follows publishes, she gets a `new_post` message instantly.

| Piece | Contract |
|---|---|
| `studio/settings.py` | `"channels"` in `INSTALLED_APPS`; `ASGI_APPLICATION = "studio.asgi.application"`; `CHANNEL_LAYERS`: `channels.layers.InMemoryChannelLayer` when `SPOTLIGHT_REDIS_URL` is empty, `channels_redis.core.RedisChannelLayer` with `"CONFIG": {"hosts": [SPOTLIGHT_REDIS_URL]}` otherwise |
| `studio/asgi.py` | `application = ProtocolTypeRouter({"http": django_asgi_app, "websocket": AllowedHostsOriginValidator(URLRouter(websocket_urlpatterns))})` |
| `spotlight/routing.py` | `websocket_urlpatterns` with `path("ws/spotlight/<slug:handle>/", LiveConsumer.as_asgi())` |
| `spotlight/consumers.py` | `LiveConsumer(AsyncJsonWebsocketConsumer)`: joins `group_for(handle)` on connect, leaves on disconnect, and sends `event["payload"]` as JSON for messages of type `"live.event"` |
| `spotlight/live.py` | `group_for(handle) -> str` (for example `"creator.mina"`); `push(handle, payload: dict)` sends `{"type": "live.event", "payload": payload}` to that group |
| After an event is processed | the post's creator receives `{"type": "activity", "post_id": <id>, "kind": "view" \| "like"}` |
| After a fan-out | each follower receives `{"type": "new_post", "post_id": <id>, "title": "...", "creator": "<handle>"}`; nobody else does |

Do **not** add `"daphne"` to `INSTALLED_APPS`: that would swap `runserver` for an ASGI server for every app in your studio. You run Daphne yourself when you want WebSockets (see Try it).

## Steps

1. **Settings.** `"channels"` in `INSTALLED_APPS`, `ASGI_APPLICATION`, and the `if SPOTLIGHT_REDIS_URL: ... else: ...` for `CHANNEL_LAYERS`. Run your checks: the settings check goes green. ✿

2. **Push.** `spotlight/live.py` with `group_for` and `push`, using `async_to_sync(get_channel_layer().group_send)`.

3. **The consumer.** `spotlight/consumers.py`: in `connect`, read the handle from `self.scope["url_route"]["kwargs"]["handle"]`, store the group name on `self`, `group_add`, then `accept()`. `disconnect` does `group_discard`. `live_event(self, event)` does `send_json(event["payload"])`.

4. **Routing.** `spotlight/routing.py` with `websocket_urlpatterns`, then rewrite `studio/asgi.py`: call `get_asgi_application()` **first** (it sets Django up), then import Channels' routers and your routing, then build `application` as in the table. Run your checks: the socket connects. ✿

5. **Publish from the services.** In `record_event`, after scoring, find the post's creator handle (one `values_list("creator__handle", flat=True)` query) and `live.push(handle, {...activity...})`. In `notify_followers`, load the follower `Creator`s (`Creator.objects.filter(following__creator=post.creator)`), keep the `bulk_create`, then push the `new_post` message to each follower. Run your checks. ✿

## Done when

- Channels is installed, `ASGI_APPLICATION` points at `studio.asgi.application`, and the local channel layer is in-memory.
- A WebSocket to `/ws/spotlight/<handle>/` connects through `studio/asgi.py`.
- `live.push(handle, payload)` delivers exactly `payload` to that creator's open socket.
- A fan-out pushes `new_post` to each follower's socket and to nobody else's.
- Processing an event pushes `activity` to the post creator's socket.

## Try it

`runserver` speaks WSGI only, so start the ASGI server on another port, in your studio folder:

```sh
uv run daphne -p 8001 studio.asgi:application
```

Open http://127.0.0.1:8001/api/spotlight/trending/ in the browser, open the developer console (F12) and paste:

```js
const ws = new WebSocket("ws://127.0.0.1:8001/ws/spotlight/mina/");
ws.onmessage = (e) => console.log("live:", e.data);
```

Now like one of Mina's posts **through port 8001** (the in-memory layer lives inside that one process):

```sh
curl -X POST http://127.0.0.1:8001/api/spotlight/posts/1/events/ -H "Content-Type: application/json" -d "{\"kind\": \"like\"}"
```

The console prints `live: {"type": "activity", "post_id": 1, "kind": "like"}` the moment the request lands. ✿

## If you get stuck

- **`AppRegistryNotReady` when importing `studio.asgi`**: call `get_asgi_application()` before importing your consumers or routing.
- **The socket connects but no message arrives**: the group in `connect()` and the group in `push()` differ. Use `group_for(handle)` in both.
- **`ValueError: No handler for message type live.event`**: the method must be called `live_event`.
- **The socket is refused (403)**: `AllowedHostsOriginValidator` checks the page's origin against `ALLOWED_HOSTS`; open the page from `127.0.0.1` or `localhost`.

## Run it for real

Optional. With a real Redis running and `SPOTLIGHT_REDIS_URL` set (stage 1), `CHANNEL_LAYERS` switches to `RedisChannelLayer`. Start Daphne in one terminal and the Celery worker (stage 3, `SPOTLIGHT_CELERY_EAGER=0`) in another. Now a like is scored by the worker process, published through Redis, and arrives on a socket held by the Daphne process: two processes, one live update. Start a second Daphne on port 8002 with a socket open on each, and both receive it. That is horizontal scaling for WebSockets.
