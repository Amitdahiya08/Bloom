"""
Settings for your studio (one Django project that holds every app you build).

You will edit two parts of this file during the journey:
  * INSTALLED_APPS: add each new app you start.
  * Anything a stage brief asks for (it always tells you exactly where).
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# This key is only for learning on your own machine. A real site keeps it secret.
SECRET_KEY = "django-insecure-bloom-studio-local-only"
DEBUG = True
ALLOWED_HOSTS = ["127.0.0.1", "localhost", "testserver"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "studio",
    # Your apps go below this line, one per project, for example "diary",
    "channels",
    "spotlight",
]

MIDDLEWARE = [
    "spotlight.observability.RequestIdMiddleware",  # first, so everything after it has an ID
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "studio.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "studio.wsgi.application"

# SQLite: a whole database in one file (db.sqlite3). Nothing to install.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        # Spotlight: in Docker the database file lives on a shared volume (DJANGO_DB_PATH).
        "NAME": os.environ.get("DJANGO_DB_PATH", BASE_DIR / "db.sqlite3"),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Spotlight: where Redis lives. Empty means "use the in-process fake Redis" (fakeredis),
# which is what Bloom's checks use. To run against a real Redis server, set
# SPOTLIGHT_REDIS_URL=redis://localhost:6379/0 before starting the server.
SPOTLIGHT_REDIS_URL = os.environ.get("SPOTLIGHT_REDIS_URL", "")
SPOTLIGHT_CACHE_SECONDS = int(os.environ.get("SPOTLIGHT_CACHE_SECONDS", "60"))

# Spotlight: Celery reads every setting that starts with CELERY_ (see studio/celery.py).
# Locally (and in Bloom's checks) tasks run "eagerly": right away, inside the request, no
# worker needed. Set SPOTLIGHT_CELERY_EAGER=0 and a SPOTLIGHT_REDIS_URL to use real workers.
CELERY_BROKER_URL = SPOTLIGHT_REDIS_URL or "memory://"
CELERY_TASK_ALWAYS_EAGER = os.environ.get("SPOTLIGHT_CELERY_EAGER", "1") == "1"
CELERY_TASK_EAGER_PROPAGATES = True  # an error in an eager task is raised, not hidden
CELERY_TASK_ACKS_LATE = True  # a task leaves the queue only after it finished: at-least-once
CELERY_WORKER_PREFETCH_MULTIPLIER = 1  # each worker takes one task at a time

# Spotlight: WebSockets with Django Channels. ASGI is the async twin of WSGI: it can hold a
# connection open. A channel layer carries messages between processes: the in-memory one
# works inside one process (and in Bloom's checks); Redis connects every process and worker.
ASGI_APPLICATION = "studio.asgi.application"
if SPOTLIGHT_REDIS_URL:
    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels_redis.core.RedisChannelLayer",
            "CONFIG": {"hosts": [SPOTLIGHT_REDIS_URL]},
        }
    }
else:
    CHANNEL_LAYERS = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}

# Spotlight: structured logs. Every line from the "spotlight" loggers is one JSON object.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {"()": "spotlight.observability.JsonFormatter"},
    },
    "handlers": {
        "json_console": {"class": "logging.StreamHandler", "formatter": "json"},
    },
    "loggers": {
        "spotlight": {"handlers": ["json_console"], "level": os.environ.get("SPOTLIGHT_LOG_LEVEL", "INFO"), "propagate": False},
    },
}
