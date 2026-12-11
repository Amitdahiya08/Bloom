from django.contrib import messages
from django.db.models import Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from closet.forms import OutfitForm
from closet.models import Category, Item, Outfit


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
