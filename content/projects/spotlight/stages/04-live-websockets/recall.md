## Remember

- **WebSocket**: one long-lived, two-way connection that starts as an HTTP upgrade; the server can push.
- **Polling** asks repeatedly (wasteful, late); **long polling** holds a request until news; **SSE** is one-way server push.
- **ASGI** serves long-lived connections; Daphne runs it; `runserver` stays WSGI for the rest of your studio.
- **Consumer**: connect (join group, accept), handlers per message type, disconnect (leave group).
- **Group + `group_send`** = pub/sub: the sender publishes to a name, every subscribed socket receives.
- **Channel layer**: in-memory inside one process; Redis across web servers and workers.
- Pushes are best-effort; the database remains the source of truth.

## Interview questions

<details><summary>WebSockets vs polling vs long polling vs SSE?</summary>

Polling is simplest and works everywhere, but most requests return nothing and updates arrive late by up to the interval; fine for slow-changing data. Long polling holds each request open until there is news, which is lower latency but still one request per message. Server-Sent Events keep one HTTP response open for server-to-client messages only; great for feeds and dashboards. WebSockets are two-way and low overhead per message; the choice for chat, games, collaborative editing and live dashboards where the client also sends. The cost is long-lived connections the servers must hold and scale.
</details>

<details><summary>How do WebSockets work with ten servers behind a load balancer?</summary>

Each socket lives on one server, but the event that should reach it may happen anywhere (another server or a background worker). A shared pub/sub layer solves it: every server subscribes, through a Redis channel layer, to the groups its connected clients care about, and any process publishes to a group. The load balancer must support the WebSocket upgrade and long-lived connections. Servers are otherwise stateless, so you scale by adding more; when a server restarts, clients reconnect to another one.
</details>

<details><summary>What happens to a live update when the user is offline?</summary>

The push is lost: channel layers do not store messages for disconnected clients. So the live channel is only the fast path. The durable state (notifications, counts) is written to the database, and when the client reconnects it fetches what it missed over a normal API call, often "everything since my last seen id or timestamp".
</details>

<details><summary>What is pub/sub, and how is it different from a task queue?</summary>

In pub/sub a publisher sends a message to a topic or group and every current subscriber gets a copy; if nobody is listening, it is dropped. In a task queue each message is delivered to one worker, and it waits in the queue until someone takes it. Live updates are pub/sub (everyone watching should see it); background jobs are a queue (exactly one worker should do each job).
</details>

## Traps

- Adding `daphne` to `INSTALLED_APPS` and changing `runserver` for every app in the studio.
- Using the in-memory layer with several processes and wondering why the worker's pushes never arrive.
- Importing consumers before `get_asgi_application()` in `asgi.py`.
- Treating the socket as storage: anything important must also be saved.
