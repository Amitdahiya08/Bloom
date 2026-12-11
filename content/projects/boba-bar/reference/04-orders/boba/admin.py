from django.contrib import admin

from boba.models import Drink, Order, OrderItem


@admin.register(Drink)
class DrinkAdmin(admin.ModelAdmin):
    list_display = ["name", "price", "is_available"]


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["id", "customer_name", "total", "created_at"]
    inlines = [OrderItemInline]
