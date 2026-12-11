from django.contrib import admin

from .models import Plant, Reminder, Room, Watering

admin.site.register(Room)
admin.site.register(Plant)
admin.site.register(Watering)


@admin.register(Reminder)
class ReminderAdmin(admin.ModelAdmin):
    list_display = ["plant", "due_on", "created_at"]
