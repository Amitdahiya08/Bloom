# Plant Pal's pages. Keep views thin: they ask for data, then render it.
from django.contrib import messages
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import services
from .models import Plant


def plant_list(request: HttpRequest) -> HttpResponse:
    plants = Plant.objects.select_related("room").prefetch_related("waterings")
    return render(request, "plants/plant_list.html", {"plants": plants})


def stats(request: HttpRequest) -> HttpResponse:
    return render(request, "plants/stats.html", {"rooms": services.cached_room_stats()})


@require_POST
def water(request: HttpRequest, pk: int) -> HttpResponse:
    plant = get_object_or_404(Plant, pk=pk)
    services.water_plant(plant, on=timezone.localdate())
    messages.success(request, f"{plant.name} is watered.")
    return redirect("plants:list")
