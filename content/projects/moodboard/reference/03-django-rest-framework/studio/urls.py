"""
The front door of your studio: every URL starts here.

Each project adds one line to urlpatterns, for example:
    path("diary/", include("diary.urls")),
"""
from django.contrib import admin
from django.urls import include, path  # noqa: F401  (include is for your apps)

from studio import views

urlpatterns = [
    path("", views.welcome, name="welcome"),
    path("admin/", admin.site.urls),
    # Your apps go below this line.
    path("accounts/", include("django.contrib.auth.urls")),
    path("pins/", include("pins.urls")),
    path("api/pins/", include("pins.api_urls")),
]
