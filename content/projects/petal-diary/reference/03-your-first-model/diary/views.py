from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import timezone

from diary.models import Entry


def home(request: HttpRequest) -> HttpResponse:
    context = {
        "today": timezone.localdate(),  # today's date in your studio's time zone
        "moods": Entry.Mood.labels,  # one source of truth: the model's choices
    }
    return render(request, "diary/home.html", context)
