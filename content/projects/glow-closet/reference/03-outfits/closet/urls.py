from django.urls import path

from closet import views

app_name = "closet"

urlpatterns = [
    path("", views.home, name="home"),
    path("categories/<int:pk>/", views.category_detail, name="category_detail"),
    path("items/", views.item_list, name="item_list"),
    path("outfits/", views.outfit_list, name="outfit_list"),
    path("outfits/new/", views.outfit_create, name="outfit_create"),
    path("outfits/<int:pk>/", views.outfit_detail, name="outfit_detail"),
]
