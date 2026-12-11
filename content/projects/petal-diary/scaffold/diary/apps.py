# Tells Django about the "diary" app. You will rarely touch this file.
from django.apps import AppConfig


class DiaryConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "diary"
