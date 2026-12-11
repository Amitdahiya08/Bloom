"""URLs for the salon API. studio/urls.py includes them under /api/salon/."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from salon import views

app_name = "salon"

router = DefaultRouter()
router.register("services", views.ServiceViewSet, basename="service")
router.register("stylists", views.StylistViewSet, basename="stylist")
router.register("bookings", views.BookingViewSet, basename="booking")

urlpatterns = [
    path("slots/", views.AvailableSlotsView.as_view(), name="slot-list"),
    path("", include(router.urls)),
]
