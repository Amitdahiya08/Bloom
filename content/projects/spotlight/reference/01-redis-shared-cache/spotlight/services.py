"""
Spotlight's business rules. Views and (later) background tasks call these functions;
nothing here knows about HTTP.
"""
import json
from typing import Any

from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder

from spotlight.models import Creator, Post
from spotlight.redis_client import get_redis


def creator_cache_key(handle: str) -> str:
    return f"spotlight:creator:{handle}"


def publish_post(*, creator: Creator, title: str) -> Post:
    """Save a new post and delete the creator's cached profile, which is now out of date."""
    post = Post.objects.create(creator=creator, title=title)
    get_redis().delete(creator_cache_key(creator.handle))
    return post


def build_profile(handle: str) -> dict[str, Any]:
    """The profile, straight from the database. Raises Creator.DoesNotExist."""
    creator = Creator.objects.get(handle=handle)
    return {
        "handle": creator.handle,
        "display_name": creator.display_name,
        "post_count": creator.posts.count(),
        "latest_posts": list(creator.posts.values("id", "title", "created_at")[:5]),
    }


def creator_profile(handle: str) -> dict[str, Any]:
    """Cache-aside: answer from Redis when we can, otherwise build, store with a TTL, answer."""
    key = creator_cache_key(handle)
    cached = get_redis().get(key)
    if cached is not None:
        return json.loads(cached)
    payload = json.dumps(build_profile(handle), cls=DjangoJSONEncoder)
    get_redis().set(key, payload, ex=settings.SPOTLIGHT_CACHE_SECONDS)
    return json.loads(payload)
