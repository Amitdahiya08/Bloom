from django.contrib import admin

from .models import Plant, Room, Watering

admin.site.register(Room)
admin.site.register(Plant)
admin.site.register(Watering)
