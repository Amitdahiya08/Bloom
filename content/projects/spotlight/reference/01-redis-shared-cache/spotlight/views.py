"""
Spotlight's API views. Keep them thin: read the request, call a function in
spotlight/services.py (or hand the work to a background task), return a Response.
"""
from rest_framework import mixins, status, viewsets
from rest_framework.response import Response

from spotlight import services
from spotlight.models import Creator, Post
from spotlight.serializers import PostSerializer


class PostViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = Post.objects.select_related("creator")
    serializer_class = PostSerializer

    def perform_create(self, serializer: PostSerializer) -> None:
        serializer.instance = services.publish_post(**serializer.validated_data)


class CreatorViewSet(viewsets.GenericViewSet):
    lookup_field = "handle"

    def retrieve(self, request, handle: str) -> Response:
        try:
            return Response(services.creator_profile(handle))
        except Creator.DoesNotExist:
            return Response({"error": f"No creator called @{handle}."}, status=status.HTTP_404_NOT_FOUND)
