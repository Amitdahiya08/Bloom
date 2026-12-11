"""
Spotlight's business rules. Views and (later) background tasks call these functions;
nothing here knows about HTTP.
"""
import json
from typing import Any

from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder

from spotlight import live, trending
from spotlight.models import Creator, Notification, Post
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


def record_event(post_id: int, kind: str, at: float) -> None:
    """A view or a like happened to a post at moment `at`: score it, tell the creator live."""
    trending.record(get_redis(), post_id, kind, at)
    handle = Post.objects.filter(pk=post_id).values_list("creator__handle", flat=True).first()
    if handle:
        live.push(handle, {"type": "activity", "post_id": post_id, "kind": kind})


def trending_posts(limit: int, at: float) -> list[dict[str, Any]]:
    """The hottest posts with their scores, posts loaded in ONE query (no N+1)."""
    ranked = trending.top(get_redis(), limit, at)
    posts = Post.objects.select_related("creator").in_bulk([post_id for post_id, _ in ranked])
    return [
        {"post": {"id": p.id, "title": p.title, "creator": p.creator.handle}, "score": score}
        for post_id, score in ranked
        if (p := posts.get(post_id))
    ]


def notify_followers(post_id: int) -> int:
    """Fan-out on write: one notification and one live message per follower. Returns the follower count.

    Running it twice creates nothing new: the unique constraint plus ignore_conflicts
    skip the notifications that already exist.
    """
    post = Post.objects.select_related("creator").get(pk=post_id)
    followers = list(Creator.objects.filter(following__creator=post.creator))
    Notification.objects.bulk_create(
        [Notification(recipient=f, post=post) for f in followers], ignore_conflicts=True
    )
    message = {"type": "new_post", "post_id": post.id, "title": post.title, "creator": post.creator.handle}
    for follower in followers:
        live.push(follower.handle, message)
    return len(followers)


def notifications_for(handle: str) -> list[dict[str, Any]]:
    """The creator's newest notifications. Raises Creator.DoesNotExist."""
    creator = Creator.objects.get(handle=handle)
    rows = creator.notifications.select_related("post__creator")[:50]
    return [
        {"id": n.id, "post_id": n.post_id, "post_title": n.post.title, "creator": n.post.creator.handle, "created_at": n.created_at}
        for n in rows
    ]
