## What you will build

The trending leaderboard. Fans send events (a view or a like) to a post; each event adds points to the post in the current hour's sorted set, and `/api/spotlight/trending/` returns the hottest posts of the last six hours, recent hours counting more.

| Piece | Contract |
|---|---|
| `spotlight/trending.py` | `record(r, post_id, kind, at)` and `top(r, limit, at)`, where `r` is a Redis client and `at` a Unix timestamp (float) |
| Points | `view` = 1, `like` = 5 |
| Buckets | one sorted set per hour, key `spotlight:trending:<int(at // 3600)>`, member = post id; each write sets its expiry to 7 hours |
| `top(...)` | adds the current hour and the 5 before it, weights `0.5 ** age` (1, 0.5, 0.25…); returns `[(post_id: int, score: float), ...]`, highest first, at most `limit` |
| `POST /api/spotlight/posts/<id>/events/` (`spotlight:post-events`) | body `{"kind": "view" \| "like"}`; answers `202` `{"status": "accepted"}`; other kinds `400`; unknown post `404`. The time comes from `clock.now()` |
| `GET /api/spotlight/trending/` (`spotlight:trending`) | `{"results": [{"post": {"id", "title", "creator"}, "score"}, ...]}`, hottest first, `creator` is the handle; `?limit=` (default 10); posts loaded in **one** query |

**202 Accepted** means "I have taken your request and will process it", not "done". Right now you score the event inside the request; next stage hands it to a background worker, and the answer stays the same.

## Steps

1. **Record.** In `spotlight/trending.py` define the constants (`HOUR`, `WINDOW_HOURS`, `DECAY`, `POINTS`), a `bucket_key(at)` helper and `record(r, post_id, kind, at)`: `zincrby` then `expire`, in one pipeline. Run your checks: the first trending check goes green. ✿

2. **Top.** `top(r, limit, at)`: build `{bucket_key(at - age * HOUR): DECAY ** age for age in range(WINDOW_HOURS)}`, then in one pipeline `zunionstore` into a temporary key, `zrevrange(tmp, 0, limit - 1, withscores=True)` and `delete(tmp)`. `pipe.execute()` returns the three results as a list; you need the middle one. Convert each member with `int()`.

3. **Services.** In `spotlight/services.py`: `record_event(post_id, kind, at)` calls `trending.record(get_redis(), ...)`; `trending_posts(limit, at)` calls `top`, loads the posts with `Post.objects.select_related("creator").in_bulk(ids)`, and builds the results in the ranked order (skip an id whose post was deleted).

4. **The events endpoint.** An `EventSerializer` with `kind = serializers.ChoiceField(choices=["view", "like"])`. On `PostViewSet`, an `@action(detail=True, methods=["post"]) def events(...)`: `self.get_object()` (404 for free), validate, `services.record_event(post.id, kind, clock.now())`, answer 202. Import the module: `from spotlight import clock`.

5. **The trending endpoint.** A function view with `@api_view(["GET"])` that reads `limit` from `request.query_params` (cap it, say at 50) and answers `{"results": services.trending_posts(limit, clock.now())}`. Add `path("trending/", views.trending_now, name="trending")` to `urlpatterns` next to the router's URLs. Run your checks. ✿

## Done when

- `record` then `top` puts a liked post on the board with 5 points; likes outrank views.
- An event one hour old counts half; six hours old has left the window.
- Each hour's key is `spotlight:trending:<hour>` and expires in about 7 hours.
- The events endpoint answers 202, 400 for an unknown kind, 404 for an unknown post.
- `/api/spotlight/trending/` returns post id, title, creator and score, hottest first, in at most one query, and honours `?limit=`.

## Try it

Open http://127.0.0.1:8000/api/spotlight/posts/1/events/ and POST `{"kind": "like"}` a few times with the browsable form, then `{"kind": "view"}` on another post. Open http://127.0.0.1:8000/api/spotlight/trending/ and watch the order. Or with curl:

```sh
curl -X POST http://127.0.0.1:8000/api/spotlight/posts/1/events/ -H "Content-Type: application/json" -d "{\"kind\": \"like\"}"
```

## If you get stuck

- **`top()` returns members as strings like `'7'`**: Redis stores members as text; return `int(member)`.
- **The six-hour-old like still counts**: `range(WINDOW_HOURS)` gives ages 0 to 5, which is six buckets; check you did not use `range(WINDOW_HOURS + 1)`.
- **The trending check counts many queries**: you call `Post.objects.get` per result. Load them all at once with `in_bulk`.
- **The events check says nothing reached the board**: the view must use `clock.now()`, not `time.time()`, so the test's fixed time is used.
