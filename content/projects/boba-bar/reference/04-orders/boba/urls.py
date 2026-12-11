from django.urls import path

from boba import views

app_name = "boba"

urlpatterns = [
    path("drinks/", views.drink_list, name="drink-list"),
    path("drinks/<int:pk>/", views.drink_detail, name="drink-detail"),
    path("orders/", views.order_list, name="order-list"),
    path("orders/<int:pk>/", views.order_detail, name="order-detail"),
]
