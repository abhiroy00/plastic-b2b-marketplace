from django.conf import settings
from django.contrib import admin
from django.urls import include, path

from apps.core.views import metrics_view

urlpatterns = [
    path("api/v1/", include("apps.core.urls")),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/organizations/", include("apps.organizations.urls")),
    path("metrics", metrics_view, name="metrics"),  # internal only; blocked at Nginx
]

if settings.ADMIN_ENABLED:
    # Technical administration only. The business Super Admin Portal is the React app.
    urlpatterns.append(path(settings.ADMIN_URL, admin.site.urls))
