from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from diary.models import Entry


def home(request: HttpRequest) -> HttpResponse:
    context = {
        "today": timezone.localdate(),  # today's date in your studio's time zone
        "moods": Entry.Mood.labels,  # one source of truth: the model's choices
        "entries": Entry.objects.order_by("-created_at"),  # newest first
    }
    return render(request, "diary/home.html", context)


def entry_detail(request: HttpRequest, pk: int) -> HttpResponse:
    entry = get_object_or_404(Entry, pk=pk)
    return render(request, "diary/entry_detail.html", {"entry": entry})
