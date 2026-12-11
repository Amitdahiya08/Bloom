"""
The salon's API views. Thin on purpose: read the request, call a function in
salon/services.py, turn the result into a Response.
"""
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import BaseThrottle, UserRateThrottle
from rest_framework.views import APIView

from salon import services
from salon.models import Booking, Payment, Service, Stylist
from salon.payments import GatewayTimeout, get_gateway
from salon.serializers import (
    AvailabilityQuerySerializer,
    BookingRequestSerializer,
    BookingSerializer,
    PaymentRequestSerializer,
    PaymentSerializer,
    ServiceSerializer,
    SlotSerializer,
    StylistSerializer,
)

MAX_KEY_LENGTH = 100
PAYMENT_STATUS_CODES = {
    Payment.Status.PAID: status.HTTP_200_OK,
    Payment.Status.FAILED: status.HTTP_402_PAYMENT_REQUIRED,
    Payment.Status.PENDING: status.HTTP_202_ACCEPTED,
}


def error(message: str, code: int) -> Response:
    """Every salon error has the same shape: {"error": "..."}."""
    return Response({"error": message}, status=code)


class SalonPagination(PageNumberPagination):
    """?page=2 gives the next 10. The answer is {"count", "next", "previous", "results"}."""

    page_size = 10


class BookingRateThrottle(UserRateThrottle):
    """At most 10 booking attempts a minute per customer (per user, or per IP address)."""

    scope = "salon_bookings"
    rate = "10/minute"


class ServiceViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Service.objects.all()
    serializer_class = ServiceSerializer
    permission_classes = [AllowAny]
    pagination_class = SalonPagination


class StylistViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Stylist.objects.prefetch_related("services")
    serializer_class = StylistSerializer
    permission_classes = [AllowAny]
    pagination_class = SalonPagination


class AvailableSlotsView(APIView):
    """GET /api/salon/slots/?stylist=<id>&date=YYYY-MM-DD: free slots that day."""

    permission_classes = [AllowAny]

    def get(self, request: Request) -> Response:
        query = AvailabilityQuerySerializer(data=request.query_params)
        if not query.is_valid():
            return Response(
                {"error": "Send ?stylist=<id>&date=YYYY-MM-DD.", "details": query.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )
        slots = services.available_slots(query.validated_data["stylist"], query.validated_data["date"])
        return Response(SlotSerializer(slots, many=True).data)


class BookingViewSet(mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """POST /api/salon/bookings/ to book, GET /api/salon/bookings/<id>/ to look."""

    queryset = Booking.objects.select_related("slot")
    serializer_class = BookingSerializer
    permission_classes = [AllowAny]

    def get_throttles(self) -> list[BaseThrottle]:
        if self.action == "create":
            return [BookingRateThrottle()]
        return super().get_throttles()

    def create(self, request: Request) -> Response:
        incoming = BookingRequestSerializer(data=request.data)
        incoming.is_valid(raise_exception=True)
        key = request.headers.get("Idempotency-Key") or None
        if key and len(key) > MAX_KEY_LENGTH:
            return error(f"Idempotency-Key can be at most {MAX_KEY_LENGTH} characters.", status.HTTP_400_BAD_REQUEST)
        try:
            booking = services.book_slot(**incoming.validated_data, idempotency_key=key)
        except services.SlotUnavailable:
            return error("Sorry, this slot was just taken. Please pick another one.", status.HTTP_409_CONFLICT)
        except services.IdempotencyKeyReused:
            return error(
                "This Idempotency-Key was already used for a different booking. Use a new key for a new booking.",
                status.HTTP_422_UNPROCESSABLE_ENTITY,
            )
        return Response(BookingSerializer(booking).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def pay(self, request: Request, pk: str) -> Response:
        """POST /api/salon/bookings/<id>/pay/ with {"token": "tok_ok"}."""
        incoming = PaymentRequestSerializer(data=request.data)
        incoming.is_valid(raise_exception=True)
        try:
            payment = services.pay_for_booking(
                booking=self.get_object(), token=incoming.validated_data["token"], gateway=get_gateway()
            )
        except services.BookingNotPayable as exc:
            return error(str(exc), status.HTTP_409_CONFLICT)
        data = PaymentSerializer(payment).data
        if payment.status == Payment.Status.FAILED:
            data["error"] = "The card was declined. Try another card before your hold runs out."
        return Response(data, status=PAYMENT_STATUS_CODES[payment.status])

    @action(detail=True, methods=["post"])
    def cancel(self, request: Request, pk: str) -> Response:
        """POST /api/salon/bookings/<id>/cancel/"""
        try:
            booking = services.cancel_booking(booking=self.get_object(), gateway=get_gateway())
        except services.BookingNotCancellable as exc:
            return error(str(exc), status.HTTP_409_CONFLICT)
        except GatewayTimeout:
            return error("The payment provider did not answer. Nothing changed: please try again.",
                         status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(BookingSerializer(booking).data)
