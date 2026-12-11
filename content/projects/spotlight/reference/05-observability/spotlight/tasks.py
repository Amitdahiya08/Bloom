"""
Background work. A view calls task.delay(...): the call becomes a message on the
queue, and a Celery worker runs the function later, outside the request.
"""
import logging

import redis
from celery import shared_task

from spotlight import metrics, services

logger = logging.getLogger(__name__)


@shared_task(autoretry_for=(redis.ConnectionError,), retry_backoff=True, max_retries=5)
def process_event(post_id: int, kind: str, at: float) -> None:
    """Score one view or like on the trending board."""
    services.record_event(post_id, kind, at)
    metrics.incr("events_processed")
    logger.info("event processed", extra={"post_id": post_id, "kind": kind})


@shared_task
def fan_out_new_post(post_id: int) -> int:
    """Tell every follower about a new post. Safe to run twice."""
    sent = services.notify_followers(post_id)
    metrics.incr("notifications_sent", sent)
    logger.info("fan-out finished", extra={"post_id": post_id, "followers": sent})
    return sent
