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
from pay.models import Journal, Wallet
from pay.serializers import AmountSerializer, JournalSerializer, TransferRequestSerializer, WalletSerializer


def error(message: str, code: int) -> Response:
    """Every Petal Pay error has the same shape: {"error": "..."}."""
    return Response({"error": message}, status=code)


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


class TransferViewSet(mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """POST /api/pay/transfers/ to send money, GET /api/pay/transfers/<id>/ to look at one."""

    queryset = Journal.objects.filter(kind="transfer").prefetch_related("entries")
    serializer_class = JournalSerializer
    permission_classes = [AllowAny]

    def create(self, request: Request) -> Response:
        incoming = TransferRequestSerializer(data=request.data)
        incoming.is_valid(raise_exception=True)
        data = incoming.validated_data
        try:
            journal = services.transfer(data["from_wallet"], data["to_wallet"], data["amount"], memo=data["memo"])
        except services.SameWallet as exc:
            return error(str(exc), status.HTTP_400_BAD_REQUEST)
        except services.InsufficientFunds as exc:
            return error(str(exc), status.HTTP_409_CONFLICT)
        return Response(JournalSerializer(journal).data, status=status.HTTP_201_CREATED)
