"""URLs for the Spotlight API. studio/urls.py includes them under /api/spotlight/."""
from django.urls import path
from rest_framework.routers import DefaultRouter

from spotlight import views

app_name = "spotlight"

router = DefaultRouter()
router.register("posts", views.PostViewSet, basename="post")
router.register("creators", views.CreatorViewSet, basename="creator")

urlpatterns = [
    path("trending/", views.trending_now, name="trending"),
    path("metrics", views.metrics_view, name="metrics"),
    path("health", views.health, name="health"),
    *router.urls,
]
