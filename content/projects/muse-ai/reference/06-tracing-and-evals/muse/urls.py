"""URLs for the Muse API. studio/urls.py includes them under /api/muse/."""
from django.urls import path
from rest_framework.routers import DefaultRouter

from muse import views

app_name = "muse"

router = DefaultRouter()
router.register("conversations", views.ConversationViewSet, basename="conversation")
router.register("notes", views.NoteViewSet, basename="note")
router.register("traces", views.TraceViewSet, basename="trace")

urlpatterns = [
    path("ask/", views.ask, name="ask"),
    path("plan/", views.plan, name="plan"),
    *router.urls,
]
