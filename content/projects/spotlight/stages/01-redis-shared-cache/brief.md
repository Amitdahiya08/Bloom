## What you will build

The first two pieces of Spotlight: creators and posts in the database, and a creator profile served from Redis with cache-aside. Publishing a post deletes the cached profile, so fans never see an old post count for long.

When you started Spotlight, Bloom installed its packages into your studio (redis, fakeredis, celery, channels, channels-redis, daphne, pyyaml) with `uv add`. You can check with `uv run python -c "import redis, fakeredis"`.

| Piece | Contract |
|---|---|
| `studio/settings.py` | `"spotlight"` in `INSTALLED_APPS`; `SPOTLIGHT_REDIS_URL = os.environ.get("SPOTLIGHT_REDIS_URL", "")`; `SPOTLIGHT_CACHE_SECONDS = 60` (an int, may come from an env var) |
| `spotlight/redis_client.py` | `get_redis()`: with an empty URL, a `fakeredis.FakeRedis(decode_responses=True)`; with a URL, `redis.Redis.from_url(url, decode_responses=True)`. The **same** client every call (`@functools.cache`) |
| `Creator` | `handle` (`SlugField`, unique, max 30), `display_name` (`CharField`, max 60) |
| `Post` | `creator` (FK to `Creator`, `related_name="posts"`), `title` (max 120), `created_at` (`auto_now_add`); newest first by default |
| `GET/POST /api/spotlight/posts/` (`spotlight:post-list`) | list newest first; POST `{"creator": "mina", "title": "..."}` answers `201` with `id`, `creator` (the handle), `title`, `created_at` |
| `GET /api/spotlight/posts/<id>/` (`spotlight:post-detail`) | one post |
| `GET /api/spotlight/creators/<handle>/` (`spotlight:creator-detail`) | `{"handle", "display_name", "post_count", "latest_posts": [{"id", "title", "created_at"}, ...]}` (up to 5, newest first); unknown handle `404` |
| Cache | the profile is cached in Redis under `spotlight:creator:<handle>` with a TTL of `SPOTLIGHT_CACHE_SECONDS`; a cached request makes **zero** database queries; publishing a post deletes that key |

## Steps

1. **Switch the app on.** In `studio/settings.py` add `import os` at the top, `"spotlight"` to `INSTALLED_APPS`, and the two settings from the table at the bottom. In `studio/urls.py` add `path("api/spotlight/", include("spotlight.urls"))`.

2. **One door to Redis.** Create `spotlight/redis_client.py` with `get_redis()` as in the table. Import `fakeredis` inside the `else` branch: only the local version needs it. Run your checks: the Redis client check goes green. ✿

3. **Models.** `Creator` and `Post` in `spotlight/models.py` (`Meta.ordering = ["-created_at", "-id"]` on `Post`). Then:

   ```sh
   uv run python manage.py makemigrations spotlight
   uv run python manage.py migrate
   ```

   Register both in `spotlight/admin.py` and add a creator with handle `mina` at http://127.0.0.1:8000/admin/.

4. **The posts API.** A `PostSerializer` whose `creator` is a `serializers.SlugRelatedField(slug_field="handle", queryset=Creator.objects.all())`, a `PostViewSet` (create, list and retrieve mixins on `GenericViewSet`) and a `DefaultRouter` in `spotlight/urls.py` registered as `"posts"` with `basename="post"`. Publish through a service so the next step has one place to hook into: override `perform_create` and set `serializer.instance = services.publish_post(**serializer.validated_data)`.

5. **The profile, from the database first.** In `spotlight/services.py` write `build_profile(handle)` that returns the dict from the table (`Creator.objects.get` raises `Creator.DoesNotExist` for an unknown handle). Add a `CreatorViewSet(viewsets.GenericViewSet)` with `lookup_field = "handle"` and a `retrieve(self, request, handle)` that answers the dict, or `404` on `DoesNotExist`. Register it as `"creators"`, `basename="creator"`.

6. **Cache-aside.** Write `creator_profile(handle)`: get `spotlight:creator:<handle>` from Redis; if it is there, `json.loads` it; otherwise build, `json.dumps(..., cls=DjangoJSONEncoder)`, `set(key, payload, ex=settings.SPOTLIGHT_CACHE_SECONDS)` and return. Make the view call it.

7. **Invalidate.** `publish_post(*, creator, title)` creates the post, then deletes the creator's cache key. Run your checks. ✿

## Done when

- `get_redis()` returns the same fakeredis client every time, and it returns text, not bytes.
- POST `/api/spotlight/posts/` creates a post (201) with the creator's handle; the list is newest first.
- The creator profile shows `handle`, `display_name`, `post_count` and `latest_posts`; an unknown handle is 404.
- The second profile request makes zero database queries, and the key has a TTL.
- A new post makes the next profile request show the new count.

## Try it

Open http://127.0.0.1:8000/api/spotlight/posts/ and publish a post with the browsable form (`{"creator": "mina", "title": "Sunset reel"}`). Then open http://127.0.0.1:8000/api/spotlight/creators/mina/ twice. Peek into your (fake) Redis from the shell:

```sh
uv run python manage.py shell
>>> from spotlight.redis_client import get_redis
>>> get_redis().ttl("spotlight:creator:mina")
```

The fake Redis lives inside one process, so the shell sees an empty one. That is exactly the "each process has its own" problem a real Redis server solves (see Run it for real).

## If you get stuck

- **`ModuleNotFoundError: No module named 'redis'`**: the packages are missing from your studio. Run `uv add "redis>=5.2,<7" "fakeredis>=2.26,<3"` in your studio folder.
- **The second request still queries the database**: you check the cache but never store into it, or you store under a different key than you read.
- **Values come back as `b'...'`**: create the client with `decode_responses=True`.
- **`TypeError: Object of type datetime is not JSON serializable`**: pass `cls=DjangoJSONEncoder` to `json.dumps`.

## Run it for real

Optional, never needed for the checks. With Docker installed, start a real Redis and point your studio at it:

```sh
docker run --name spotlight-redis -p 6379:6379 -d redis:7-alpine
```

Then set the URL in the terminal where you start your site (macOS: `export SPOTLIGHT_REDIS_URL=redis://localhost:6379/0`, Windows PowerShell: `$env:SPOTLIGHT_REDIS_URL = "redis://localhost:6379/0"`) and run `uv run python manage.py runserver`. Now the shell, the server and any second server you start all share one cache: `docker exec -it spotlight-redis redis-cli KEYS "spotlight:*"` shows your keys.
