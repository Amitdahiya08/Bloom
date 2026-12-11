from django.db.models import QuerySet
from rest_framework import viewsets
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from pins.models import Board
from pins.notifications import InAppNotifier, Notifier
from pins.permissions import IsOwnerOrReadOnly
from pins.serializers import BoardSerializer, ShareSerializer
from pins.services import share_board


class BoardViewSet(viewsets.ModelViewSet):
    """Boards API: read your own and public boards, change only your own."""

    serializer_class = BoardSerializer
    authentication_classes = [TokenAuthentication, SessionAuthentication]  # token first: signed out means 401
    permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]
    notifier: Notifier = InAppNotifier()  # the one place that picks a concrete notifier

    def get_queryset(self) -> QuerySet[Board]:
        return Board.objects.visible_to(self.request.user).select_related("owner").prefetch_related("pins")

    def perform_create(self, serializer: BoardSerializer) -> None:
        serializer.save(owner=self.request.user)

    @action(detail=True, methods=["post"], serializer_class=ShareSerializer)
    def share(self, request: Request, pk: str | None = None) -> Response:
        board = self.get_object()  # runs IsOwnerOrReadOnly: only the owner may share
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        recipient = serializer.validated_data["to"]
        share_board(board=board, recipient=recipient, notifier=self.notifier)
        return Response({"shared_with": recipient.username})
