# Tells Django about the "closet" app. You will rarely touch this file.
from django.apps import AppConfig


class ClosetConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "closet"
