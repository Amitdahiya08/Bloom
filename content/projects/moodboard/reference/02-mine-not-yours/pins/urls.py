from django.urls import path

from pins import views

app_name = "pins"

urlpatterns = [
    path("", views.home, name="home"),
    path("signup/", views.signup, name="signup"),
    path("boards/new/", views.board_create, name="board-create"),
    path("boards/<int:pk>/", views.board_detail, name="board-detail"),
    path("boards/<int:pk>/pins/new/", views.pin_create, name="pin-create"),
]
