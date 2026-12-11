from django.urls import path

from diary import views

app_name = "diary"

urlpatterns = [
    path("", views.home, name="home"),
    path("new/", views.entry_create, name="create"),
    path("<int:pk>/", views.entry_detail, name="detail"),
]
