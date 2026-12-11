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
    "muse",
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

# Muse: which chat model answers. "fake" (default) is LangChain's fake chat model,
# offline and free. "ollama" is a real open-source model running on your laptop.
MUSE_PROVIDER = os.environ.get("MUSE_PROVIDER", "fake")
MUSE_OLLAMA_URL = os.environ.get("MUSE_OLLAMA_URL", "http://localhost:11434")
MUSE_OLLAMA_MODEL = os.environ.get("MUSE_OLLAMA_MODEL", "openchat")
MUSE_TEMPERATURE = 0.2
# What the fake model says, in order (it loops). None means a short greeting.
MUSE_FAKE_RESPONSES = None
# How many earlier messages Muse re-reads each turn (its short-term memory).
MUSE_HISTORY_LIMIT = 6
# The agent loop's safety stop: at most this many model calls per turn.
MUSE_MAX_STEPS = 5
# Which embedding model RAG uses: "local" (offline hashing, default) or "ollama".
MUSE_EMBEDDINGS = os.environ.get("MUSE_EMBEDDINGS", "local")
MUSE_OLLAMA_EMBED_MODEL = os.environ.get("MUSE_OLLAMA_EMBED_MODEL", "nomic-embed-text")
