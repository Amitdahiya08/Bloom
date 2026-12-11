"""
Spotlight's API views. Keep them thin: read the request, call a function in
spotlight/services.py (or hand the work to a background task), return a Response.
"""
import logging

import redis
from django.db import transaction
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.request import Request
from rest_framework.response import Response

from spotlight import clock, metrics, services, tasks
from spotlight.models import Creator, Post
from spotlight.redis_client import get_redis
from spotlight.serializers import EventSerializer, PostSerializer

logger = logging.getLogger(__name__)


class PostViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = Post.objects.select_related("creator")
    serializer_class = PostSerializer

    def perform_create(self, serializer: PostSerializer) -> None:
        post = services.publish_post(**serializer.validated_data)
        serializer.instance = post
        # Queue the fan-out only once the post is really saved, or a fast worker might not find it.
        transaction.on_commit(lambda: tasks.fan_out_new_post.delay(post.id))

    @action(detail=True, methods=["post"])
    def events(self, request: Request, pk: str) -> Response:
        post = self.get_object()
        incoming = EventSerializer(data=request.data)
        incoming.is_valid(raise_exception=True)
        kind = incoming.validated_data["kind"]
        tasks.process_event.delay(post.id, kind, clock.now())
        metrics.incr("events_accepted")
        logger.info("event accepted", extra={"post_id": post.id, "kind": kind})
        return Response({"status": "accepted"}, status=status.HTTP_202_ACCEPTED)


class CreatorViewSet(viewsets.GenericViewSet):
    lookup_field = "handle"

    def retrieve(self, request: Request, handle: str) -> Response:
        try:
            return Response(services.creator_profile(handle))
        except Creator.DoesNotExist:
            return Response({"error": f"No creator called @{handle}."}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=True)
    def notifications(self, request: Request, handle: str) -> Response:
        try:
            return Response(services.notifications_for(handle))
        except Creator.DoesNotExist:
            return Response({"error": f"No creator called @{handle}."}, status=status.HTTP_404_NOT_FOUND)


@api_view(["GET"])
def trending_now(request: Request) -> Response:
    try:
        limit = min(max(int(request.query_params.get("limit", 10)), 1), 50)
    except ValueError:
        return Response({"error": "limit must be a whole number."}, status=status.HTTP_400_BAD_REQUEST)
    return Response({"results": services.trending_posts(limit, clock.now())})


@api_view(["GET"])
def metrics_view(request: Request) -> Response:
    return Response({"counters": metrics.snapshot()})


@api_view(["GET"])
def health(request: Request) -> Response:
    """Is this process alive and can it reach Redis? Docker and load balancers ask this."""
    try:
        get_redis().ping()
    except redis.RedisError:
        return Response({"status": "degraded", "redis": "down"}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    return Response({"status": "ok", "redis": "up"})
