"""URLs for the Spotlight API. studio/urls.py includes them under /api/spotlight/."""
from rest_framework.routers import DefaultRouter

from spotlight import views

app_name = "spotlight"

router = DefaultRouter()
router.register("posts", views.PostViewSet, basename="post")
router.register("creators", views.CreatorViewSet, basename="creator")

urlpatterns = [
    *router.urls,
]
