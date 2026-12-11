"""
Idempotency keys, remembered in Redis for 24 hours.

For each key we store the request's fingerprint and the answer we gave. A retry
with the same key and the same request gets the same answer back; the same key
with a different request is a client bug (422).
"""
import hashlib
import json

from pay.redis_client import get_redis

TTL_SECONDS = 24 * 60 * 60


def fingerprint(data: dict) -> str:
    """A short, stable summary of a request body: same body, same fingerprint."""
    return hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest()


def recall(key: str) -> dict | None:
    saved = get_redis().get(f"idem:{key}")
    return json.loads(saved) if saved else None


def remember(key: str, *, fingerprint: str, status: int, body: dict) -> None:
    """SET ... NX EX: the first answer for a key wins, and Redis forgets it after a day."""
    saved = json.dumps({"fingerprint": fingerprint, "status": status, "body": body}, default=str)
    get_redis().set(f"idem:{key}", saved, nx=True, ex=TTL_SECONDS)
