from django.contrib import admin

from pins.models import Board, Notification, Pin


@admin.register(Board)
class BoardAdmin(admin.ModelAdmin):
    list_display = ["name", "owner", "is_public", "created_at"]


@admin.register(Pin)
class PinAdmin(admin.ModelAdmin):
    list_display = ["title", "board", "created_at"]


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ["user", "message", "created_at"]
