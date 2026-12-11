from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import timezone

MOODS = ["Happy", "Calm", "Grateful", "Tired", "Sad"]


def home(request: HttpRequest) -> HttpResponse:
    context = {
        "today": timezone.localdate(),  # today's date in your studio's time zone
        "moods": MOODS,
    }
    return render(request, "diary/home.html", context)
