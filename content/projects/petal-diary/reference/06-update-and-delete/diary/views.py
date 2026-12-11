from django.contrib import messages
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from diary.forms import EntryForm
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


def entry_create(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        form = EntryForm(request.POST)
        if form.is_valid():
            entry = form.save()
            return redirect("diary:detail", pk=entry.pk)  # Post/Redirect/Get
    else:
        form = EntryForm()
    return render(request, "diary/entry_form.html", {"form": form, "heading": "A new entry"})


def entry_edit(request: HttpRequest, pk: int) -> HttpResponse:
    entry = get_object_or_404(Entry, pk=pk)
    if request.method == "POST":
        form = EntryForm(request.POST, instance=entry)
        if form.is_valid():
            form.save()
            return redirect("diary:detail", pk=entry.pk)
    else:
        form = EntryForm(instance=entry)
    return render(request, "diary/entry_form.html", {"form": form, "heading": "Edit entry"})


@require_http_methods(["GET", "POST"])
def entry_delete(request: HttpRequest, pk: int) -> HttpResponse:
    entry = get_object_or_404(Entry, pk=pk)
    if request.method == "POST":
        entry.delete()
        messages.success(request, f'"{entry.title}" was deleted.')
        return redirect("diary:home")
    return render(request, "diary/entry_confirm_delete.html", {"entry": entry})
