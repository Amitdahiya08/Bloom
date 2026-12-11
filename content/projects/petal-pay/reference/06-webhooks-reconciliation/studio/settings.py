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
    "pay",
]

MIDDLEWARE = [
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
        "NAME": BASE_DIR / "db.sqlite3",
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

# Petal Pay: real infrastructure is optional. Empty means "use the local, in-process version".
# Real Redis: set PAY_REDIS_URL=redis://localhost:6379/0 before runserver.
PAY_REDIS_URL = os.environ.get("PAY_REDIS_URL", "")

# Events: "memory" keeps them in this process; "kafka" sends them to a real Kafka broker.
PAY_EVENT_BUS = os.environ.get("PAY_EVENT_BUS", "memory")
PAY_KAFKA_SERVERS = os.environ.get("PAY_KAFKA_SERVERS", "localhost:9092")

# The secret the payment provider signs its webhooks with (a real one comes from their dashboard).
PAY_WEBHOOK_SECRET = os.environ.get("PAY_WEBHOOK_SECRET", "whsec_petal_local_dev")
