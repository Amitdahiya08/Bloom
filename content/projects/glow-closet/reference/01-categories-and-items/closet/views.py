from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from closet.models import Category


def home(request: HttpRequest) -> HttpResponse:
    categories = Category.objects.order_by("name")
    return render(request, "closet/home.html", {"categories": categories})


def category_detail(request: HttpRequest, pk: int) -> HttpResponse:
    category = get_object_or_404(Category, pk=pk)
    items = category.items.order_by("name")  # every Item whose category is this one
    return render(request, "closet/category_detail.html", {"category": category, "items": items})
