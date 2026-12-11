"""Register the salon models so you can see and edit them at /admin/."""
from django.contrib import admin

from salon.models import Booking, Payment, Service, Slot, Stylist


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ["name", "duration_minutes", "price"]


@admin.register(Stylist)
class StylistAdmin(admin.ModelAdmin):
    list_display = ["name"]
    filter_horizontal = ["services"]


@admin.register(Slot)
class SlotAdmin(admin.ModelAdmin):
    list_display = ["stylist", "starts_at", "ends_at"]
    list_filter = ["stylist"]


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ["customer_name", "service", "slot", "status", "created_at"]
    list_filter = ["status"]


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ["booking", "amount", "status", "charge_id", "created_at"]
    list_filter = ["status"]
