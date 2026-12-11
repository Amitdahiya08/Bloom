"""URLs for the Muse API. studio/urls.py includes them under /api/muse/."""
from django.urls import path

from muse import views

app_name = "muse"

urlpatterns = [
    path("ask/", views.ask, name="ask"),
]
