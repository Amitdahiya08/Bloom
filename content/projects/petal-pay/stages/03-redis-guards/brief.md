## What you will build

Transfers get two guards that live in Redis: idempotency keys, so a retried transfer moves money once, and a rate limit of 10 transfers per minute per sending wallet. Locally (and in Bloom's checks) Redis is fakeredis; one setting switches to a real server.

| Piece | Contract |
|---|---|
| `studio/settings.py` | `PAY_REDIS_URL = os.environ.get("PAY_REDIS_URL", "")` (add `import os` at the top) |
| `pay/redis_client.py` | `get_redis()`: the **same** client on every call (`@functools.cache`), with `decode_responses=True`. fakeredis when `PAY_REDIS_URL` is empty, else `redis.Redis.from_url(...)` |
| `pay/ratelimit.py` | `hit(name, *, limit, window_seconds)` returns an object with `.allowed` (bool) and `.retry_after` (int seconds, 1 to window) |
| `pay/idempotency.py` | your helpers (for example `fingerprint`, `recall`, `remember`). Saved answers live under the Redis key `idem:<key>` with a TTL of at most 24 h |
| `POST /api/pay/transfers/` | more than **10** per minute from one `from_wallet` → `429` `{"error"}` with a `Retry-After` header. Each wallet has its own limit |
| | header `Idempotency-Key`: the same key with the same body again → the same status and body as the first time, money moved once. Same key, different body → `422` `{"error"}`. No key → as before |

Bloom installed `redis` and `fakeredis` into your studio when this project started (`uv add "redis>=8.2,<9" "fakeredis>=2.41,<3" "kafka-python>=3.0.13,<4"`).

## Steps

1. **The setting and the factory.** Add `PAY_REDIS_URL` to settings, then write `get_redis()` in `pay/redis_client.py` (the lesson's Clean code corner is nearly all of it; import `fakeredis` inside the function). Try it:
   ```sh
   uv run python manage.py shell -c "from pay.redis_client import get_redis; r = get_redis(); r.set('hello', 'petal'); print(r.get('hello'))"
   ```
   Run your checks: the first one goes green.

2. **The limiter.** In `pay/ratelimit.py`, a small frozen dataclass `RateLimit(allowed, retry_after)` and `hit()`: one pipeline with `incr`, `expire(..., nx=True)` and `ttl`, all on the key `ratelimit:<name>`.

3. **Limit transfers.** In `TransferViewSet.create`, after validating, call `ratelimit.hit(f"transfers:wallet:{wallet_id}", limit=10, window_seconds=60)`. When not allowed, answer 429 and set `response["Retry-After"] = str(limit.retry_after)`.

4. **Remember answers.** In `pay/idempotency.py`: `fingerprint(data)` = SHA-256 of `json.dumps(data, sort_keys=True)`; `recall(key)` reads and `json.loads` `idem:<key>`; `remember(key, *, fingerprint, status, body)` stores them with `set(..., nx=True, ex=86400)`.

5. **Use them.** In `create`, after the rate limit: read `request.headers.get("Idempotency-Key") or None`. If there is a saved answer, replay it (same fingerprint) or answer 422 (different). Otherwise move the money, then `remember` the answer you are about to return. Moving the existing try/except into a small `send_money(data) -> Response` method keeps `create` readable.

6. **Retry like a phone.** Send the same transfer twice with the same key (see Try it): same `id`, money moved once. ✿ Run your checks.

## Done when

- `get_redis()` returns one shared, working client.
- `ratelimit.hit` allows `limit` hits per window and then refuses with a `retry_after`.
- The 11th transfer from one wallet in a minute answers 429 with `Retry-After`; other wallets are unaffected.
- The same Idempotency-Key twice moves money once and answers the same both times.
- The same key with a different amount answers 422 and moves nothing.
- The saved answer lives under `idem:<key>` and expires within 24 hours.

## Try it

```sh
curl -X POST http://127.0.0.1:8000/api/pay/transfers/ -H "Content-Type: application/json" -H "Idempotency-Key: try-1" -d "{\"from_wallet\": 1, \"to_wallet\": 3, \"amount\": 1000}"
```

Run it twice: the same `id`, and Mina paid once. Change the amount and keep the key: 422. Then run it eleven times quickly with different keys: the 11th is `429`, and curl's `-i` flag shows the `Retry-After` header.

Note that fakeredis lives inside the `runserver` process, so restarting the server forgets the keys and counters. A real Redis remembers them.

### Run it for real (optional)

With Docker installed, start Redis and point Petal Pay at it (macOS/Linux shell first, then Windows PowerShell):

```sh
docker run --rm -p 6379:6379 redis:7
PAY_REDIS_URL=redis://localhost:6379/0 uv run python manage.py runserver
```

```powershell
$env:PAY_REDIS_URL = "redis://localhost:6379/0"; uv run python manage.py runserver
```

Then watch your keys live: `docker exec -it <container-id> redis-cli KEYS '*'` and `TTL idem:try-1`. Bloom's checks always use fakeredis (and clear the Redis they use), so this is your bonus, not a requirement.

## If you get stuck

- **`ModuleNotFoundError: No module named 'redis'`**: the packages are not in your studio. In your studio folder run `uv add "redis>=8.2,<9" "fakeredis>=2.41,<3"`.
- **Values come back as `b'...'`**: create the client with `decode_responses=True`.
- **The retry moves money twice**: `get_redis()` builds a new fakeredis each call, so each request sees an empty Redis. Decorate it with `@cache`.
- **The 429 never comes, or comes for everyone**: the limiter key must include the sending wallet's id, and the same name must be used on every call.
