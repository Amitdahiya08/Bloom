"""URLs for the Petal Pay API. studio/urls.py includes them under /api/pay/."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from pay import views

app_name = "pay"

router = DefaultRouter()
router.register("wallets", views.WalletViewSet, basename="wallet")
router.register("transfers", views.TransferViewSet, basename="transfer")

urlpatterns = [
    path("webhooks/provider/", views.ProviderWebhookView.as_view(), name="provider-webhook"),
    path("", include(router.urls)),
]
