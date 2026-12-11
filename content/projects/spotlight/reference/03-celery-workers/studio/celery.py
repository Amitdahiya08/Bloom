"""
The studio's Celery app. Start a worker for it with:  celery -A studio worker

Every Celery setting lives in studio/settings.py with a CELERY_ prefix
(CELERY_BROKER_URL, CELERY_TASK_ALWAYS_EAGER, ...), next to the rest of your settings.
"""
import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "studio.settings")

app = Celery("studio")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()  # finds tasks.py in every installed app
