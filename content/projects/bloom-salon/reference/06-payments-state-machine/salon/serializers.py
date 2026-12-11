"""How salon objects become JSON (and, later, how JSON becomes checked input)."""
from rest_framework import serializers

from salon.models import Booking, Payment, Service, Slot, Stylist


class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = ["id", "name", "duration_minutes", "price"]


class StylistSerializer(serializers.ModelSerializer):
    class Meta:
        model = Stylist
        fields = ["id", "name", "services"]


class SlotSerializer(serializers.ModelSerializer):
    class Meta:
        model = Slot
        fields = ["id", "starts_at", "ends_at"]


class AvailabilityQuerySerializer(serializers.Serializer):
    """Checks the query string of GET /api/salon/slots/?stylist=1&date=2031-03-14."""

    stylist = serializers.PrimaryKeyRelatedField(queryset=Stylist.objects.all())
    date = serializers.DateField()


class BookingRequestSerializer(serializers.Serializer):
    """Checks the JSON a customer sends to POST /api/salon/bookings/."""

    slot = serializers.PrimaryKeyRelatedField(queryset=Slot.objects.select_related("stylist"))
    service = serializers.PrimaryKeyRelatedField(queryset=Service.objects.all())
    customer_name = serializers.CharField(max_length=100)
    customer_email = serializers.EmailField()

    def validate(self, data: dict) -> dict:
        if not data["slot"].stylist.services.filter(pk=data["service"].pk).exists():
            raise serializers.ValidationError("This stylist does not offer that service.")
        return data


class BookingSerializer(serializers.ModelSerializer):
    starts_at = serializers.DateTimeField(source="slot.starts_at", read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "slot",
            "service",
            "starts_at",
            "customer_name",
            "customer_email",
            "status",
            "expires_at",
            "created_at",
        ]


class PaymentRequestSerializer(serializers.Serializer):
    """POST /api/salon/bookings/<id>/pay/ sends {"token": "tok_ok"}."""

    token = serializers.CharField(max_length=100)


class PaymentSerializer(serializers.ModelSerializer):
    booking_status = serializers.CharField(source="booking.status", read_only=True)

    class Meta:
        model = Payment
        fields = ["id", "booking", "amount", "status", "charge_id", "booking_status", "created_at"]
