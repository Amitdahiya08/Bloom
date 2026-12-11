"""
Petal Pay's API views. Thin, like the salon's: read the request, call a function
in pay/services.py, turn the result (or the exception) into a Response.
"""
import json
import time

from django.conf import settings
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from pay import idempotency, ratelimit, services, webhooks
from pay.models import Journal, Wallet
from pay.serializers import (
    AmountSerializer,
    CapturedPaymentSerializer,
    JournalSerializer,
    TransferRequestSerializer,
    WalletSerializer,
)


TRANSFERS_PER_MINUTE = 10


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
        limit = ratelimit.hit(f"transfers:wallet:{data['from_wallet'].pk}", limit=TRANSFERS_PER_MINUTE, window_seconds=60)
        if not limit.allowed:
            response = error("Too many transfers from this wallet. Try again in a moment.", status.HTTP_429_TOO_MANY_REQUESTS)
            response["Retry-After"] = str(limit.retry_after)
            return response

        key = request.headers.get("Idempotency-Key") or None
        request_fingerprint = idempotency.fingerprint(request.data)
        if key and (saved := idempotency.recall(key)):
            if saved["fingerprint"] != request_fingerprint:
                return error(
                    "This Idempotency-Key was used for a different transfer. Use a new key.",
                    status.HTTP_422_UNPROCESSABLE_ENTITY,
                )
            return Response(saved["body"], status=saved["status"])

        response = self.send_money(data)
        if key:
            idempotency.remember(key, fingerprint=request_fingerprint, status=response.status_code, body=response.data)
        return response

    def send_money(self, data: dict) -> Response:
        try:
            journal = services.transfer(data["from_wallet"], data["to_wallet"], data["amount"], memo=data["memo"])
        except services.SameWallet as exc:
            return error(str(exc), status.HTTP_400_BAD_REQUEST)
        except services.InsufficientFunds as exc:
            return error(str(exc), status.HTTP_409_CONFLICT)
        except services.TransferBlocked as exc:
            return Response({"error": str(exc), "rule": exc.rule}, status=status.HTTP_403_FORBIDDEN)
        return Response(JournalSerializer(journal).data, status=status.HTTP_201_CREATED)


class ProviderWebhookView(APIView):
    """
    POST /api/pay/webhooks/provider/: the payment provider tells us a card payment succeeded.

    No login here: the HMAC signature is the proof that the provider sent it.
    """

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request: Request) -> Response:
        payload = request.body  # the exact bytes that were signed; read them before request.data
        try:
            webhooks.verify(
                payload,
                timestamp=request.headers.get("X-Petal-Timestamp", ""),
                signature=request.headers.get("X-Petal-Signature", ""),
                secret=settings.PAY_WEBHOOK_SECRET,
                now=int(time.time()),
            )
        except webhooks.WebhookRejected as exc:
            return error(str(exc), status.HTTP_400_BAD_REQUEST)

        event = json.loads(payload)
        if event.get("type") != "payment.captured":
            return Response({"status": "ignored"})
        incoming = CapturedPaymentSerializer(data=event.get("data"))
        incoming.is_valid(raise_exception=True)
        journal = services.record_captured_payment(**incoming.validated_data)
        return Response({"status": "processed" if journal else "duplicate"})
