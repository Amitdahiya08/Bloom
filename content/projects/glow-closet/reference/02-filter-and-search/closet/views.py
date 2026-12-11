from django.db.models import Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from closet.models import Category, Item


def home(request: HttpRequest) -> HttpResponse:
    categories = Category.objects.order_by("name")
    return render(request, "closet/home.html", {"categories": categories})


def category_detail(request: HttpRequest, pk: int) -> HttpResponse:
    category = get_object_or_404(Category, pk=pk)
    items = category.items.order_by("name")  # every Item whose category is this one
    return render(request, "closet/category_detail.html", {"category": category, "items": items})


def item_list(request: HttpRequest) -> HttpResponse:
    color = request.GET.get("color", "").strip()
    query = request.GET.get("q", "").strip()

    items = Item.objects.exclude(in_laundry=True)  # only clothes you can wear today
    if color:
        items = items.filter(color__iexact=color)
    if query:
        items = items.filter(Q(name__icontains=query) | Q(category__name__icontains=query))

    context = {"items": items.order_by("name"), "color": color, "query": query}
    return render(request, "closet/item_list.html", context)
