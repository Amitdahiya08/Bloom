from django.db.models import QuerySet
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from pins.models import Board
from pins.serializers import BoardSerializer


class BoardViewSet(viewsets.ModelViewSet):
    """List, create, read, update and delete the logged-in user's boards."""

    serializer_class = BoardSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self) -> QuerySet[Board]:
        return self.request.user.boards.prefetch_related("pins")

    def perform_create(self, serializer: BoardSerializer) -> None:
        serializer.save(owner=self.request.user)
