from django.contrib import admin

from boba.models import Drink


@admin.register(Drink)
class DrinkAdmin(admin.ModelAdmin):
    list_display = ["name", "price", "is_available"]
