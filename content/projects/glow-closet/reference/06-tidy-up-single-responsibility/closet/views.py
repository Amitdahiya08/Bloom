"""
Views do web work only: read the request, ask services.py for data, render a page.
"""
from django.contrib import messages
from django.core.paginator import Paginator
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from closet import services
from closet.forms import OutfitForm
from closet.models import Category, Outfit

ITEMS_PER_PAGE = 10


def home(request: HttpRequest) -> HttpResponse:
    categories = Category.objects.order_by("name")
    return render(request, "closet/home.html", {"categories": categories})


def category_detail(request: HttpRequest, pk: int) -> HttpResponse:
    category = get_object_or_404(Category, pk=pk)
    items = category.items.order_by("name")
    return render(request, "closet/category_detail.html", {"category": category, "items": items})


def item_list(request: HttpRequest) -> HttpResponse:
    filters = {
        "color": request.GET.get("color", "").strip(),
        "query": request.GET.get("q", "").strip(),
        "sort": request.GET.get("sort", services.DEFAULT_SORT),
    }
    items = services.filter_items(**filters)
    page_obj = Paginator(items, ITEMS_PER_PAGE).get_page(request.GET.get("page"))
    return render(request, "closet/item_list.html", {"page_obj": page_obj, **filters})


def outfit_list(request: HttpRequest) -> HttpResponse:
    outfits = Outfit.objects.order_by("name")
    return render(request, "closet/outfit_list.html", {"outfits": outfits})


def outfit_detail(request: HttpRequest, pk: int) -> HttpResponse:
    outfit = get_object_or_404(Outfit, pk=pk)
    return render(request, "closet/outfit_detail.html", {"outfit": outfit})


def outfit_create(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        form = OutfitForm(request.POST)
        if form.is_valid():
            outfit = form.save()  # saves the outfit AND its items
            messages.success(request, f'"{outfit.name}" is ready to wear.')
            return redirect("closet:outfit_detail", pk=outfit.pk)
    else:
        form = OutfitForm()
    return render(request, "closet/outfit_form.html", {"form": form})
