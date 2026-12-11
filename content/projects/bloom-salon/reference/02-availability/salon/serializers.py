"""How salon objects become JSON (and, later, how JSON becomes checked input)."""
from rest_framework import serializers

from salon.models import Service, Slot, Stylist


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
