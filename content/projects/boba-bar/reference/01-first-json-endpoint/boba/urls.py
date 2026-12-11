from django.urls import path

from boba import views

app_name = "boba"

urlpatterns = [
    path("drinks/", views.drink_list, name="drink-list"),
]
