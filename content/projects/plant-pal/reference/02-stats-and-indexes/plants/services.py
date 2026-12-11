"""Plant Pal's business logic. Views call these functions; they never build queries themselves."""
from django.db.models import Avg, Count, Max, QuerySet

from .models import Room


def room_stats() -> QuerySet[Room]:
    """Every room with plant_count, watering_count, avg_ml and last_watered, in one query."""
    return Room.objects.annotate(
        plant_count=Count("plants", distinct=True),
        watering_count=Count("plants__waterings"),
        avg_ml=Avg("plants__waterings__amount_ml"),
        last_watered=Max("plants__waterings__watered_on"),
    ).order_by("name")
