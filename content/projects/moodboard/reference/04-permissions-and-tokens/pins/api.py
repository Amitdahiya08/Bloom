from django.db.models import QuerySet
from rest_framework import viewsets
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.permissions import IsAuthenticated

from pins.models import Board
from pins.permissions import IsOwnerOrReadOnly
from pins.serializers import BoardSerializer


class BoardViewSet(viewsets.ModelViewSet):
    """Boards API: read your own and public boards, change only your own."""

    serializer_class = BoardSerializer
    authentication_classes = [TokenAuthentication, SessionAuthentication]  # token first: signed out means 401
    permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]

    def get_queryset(self) -> QuerySet[Board]:
        return Board.objects.visible_to(self.request.user).select_related("owner").prefetch_related("pins")

    def perform_create(self, serializer: BoardSerializer) -> None:
        serializer.save(owner=self.request.user)
