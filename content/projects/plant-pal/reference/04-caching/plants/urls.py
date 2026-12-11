from django.urls import path

from . import views

app_name = "plants"

urlpatterns = [
    path("", views.plant_list, name="list"),
    path("stats/", views.stats, name="stats"),
    path("<int:pk>/water/", views.water, name="water"),
]
