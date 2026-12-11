"""
The salon's API views. Thin on purpose: read the request, call a function in
salon/services.py, turn the result into a Response.
"""
from rest_framework import mixins, status, viewsets
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from salon import services
from salon.models import Booking, Service, Stylist
from salon.serializers import (
    AvailabilityQuerySerializer,
    BookingRequestSerializer,
    BookingSerializer,
    ServiceSerializer,
    SlotSerializer,
    StylistSerializer,
)

MAX_KEY_LENGTH = 100


def error(message: str, code: int) -> Response:
    """Every salon error has the same shape: {"error": "..."}."""
    return Response({"error": message}, status=code)


class ServiceViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Service.objects.all()
    serializer_class = ServiceSerializer
    permission_classes = [AllowAny]


class StylistViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Stylist.objects.prefetch_related("services")
    serializer_class = StylistSerializer
    permission_classes = [AllowAny]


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
