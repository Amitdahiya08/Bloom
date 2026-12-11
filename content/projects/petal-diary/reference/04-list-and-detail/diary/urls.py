from django.urls import path

from diary import views

app_name = "diary"

urlpatterns = [
    path("", views.home, name="home"),
    path("<int:pk>/", views.entry_detail, name="detail"),
]
