# Plant Pal's pages. Keep views thin: they ask for data, then render it.
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from . import services
from .models import Plant


def plant_list(request: HttpRequest) -> HttpResponse:
    plants = Plant.objects.select_related("room").prefetch_related("waterings")
    return render(request, "plants/plant_list.html", {"plants": plants})


def stats(request: HttpRequest) -> HttpResponse:
    return render(request, "plants/stats.html", {"rooms": services.room_stats()})
