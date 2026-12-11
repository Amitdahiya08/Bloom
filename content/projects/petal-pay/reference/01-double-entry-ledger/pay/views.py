"""
Petal Pay's API views. Thin, like the salon's: read the request, call a function
in pay/services.py, turn the result (or the exception) into a Response.
"""
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response

from pay import services
from pay.models import Wallet
from pay.serializers import AmountSerializer, JournalSerializer, WalletSerializer


class WalletViewSet(
    mixins.CreateModelMixin, mixins.RetrieveModelMixin, mixins.ListModelMixin, viewsets.GenericViewSet
):
    """Wallets can be opened and looked at. Never edited or deleted: their history is the ledger."""

    queryset = Wallet.objects.filter(kind=Wallet.Kind.USER).order_by("id")
    serializer_class = WalletSerializer
    permission_classes = [AllowAny]

    @action(detail=True, methods=["post"])
    def topup(self, request: Request, pk: str) -> Response:
        """POST /api/pay/wallets/<id>/topup/ with {"amount": 50000} (paise)."""
        incoming = AmountSerializer(data=request.data)
        incoming.is_valid(raise_exception=True)
        journal = services.top_up(self.get_object(), incoming.validated_data["amount"])
        return Response(JournalSerializer(journal).data, status=status.HTTP_201_CREATED)
