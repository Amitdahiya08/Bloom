"""Register Spotlight's models here so you can see them at /admin/."""
from django.contrib import admin

from spotlight.models import Creator, Follow, Notification, Post


@admin.register(Creator)
class CreatorAdmin(admin.ModelAdmin):
    list_display = ["handle", "display_name"]


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ["title", "creator", "created_at"]
    list_select_related = ["creator"]


admin.site.register(Follow)
admin.site.register(Notification)
