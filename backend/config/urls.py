from django.conf import settings
from django.contrib import admin
from django.urls import include, path

from apps.core.views import metrics_view

urlpatterns = [
    path("api/v1/", include("apps.core.urls")),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/organizations/", include("apps.organizations.urls")),
    path("api/v1/sellers/", include("apps.sellers.urls")),
    path("api/v1/catalog/", include("apps.catalog.urls")),
    path("api/v1/listings/", include("apps.inventory.urls")),
    path("api/v1/requirements/", include("apps.requirements.urls")),
    path("api/v1/assignments/", include("apps.assignments.urls")),
    path("api/v1/quotations/", include("apps.quotations.urls")),
    path("api/v1/orders/", include("apps.orders.urls")),
    path("api/v1/payments/", include("apps.payments.urls")),
    path("api/v1/logistics/", include("apps.logistics.urls")),
    path("api/v1/notifications/", include("apps.notifications.urls")),
    path("api/v1/communications/", include("apps.communications.urls")),
    path("api/v1/reviews/", include("apps.reviews.urls")),
    path("api/v1/complaints/", include("apps.complaints.urls")),
    path("api/v1/audit/", include("apps.audit.urls")),
    path("api/v1/analytics/", include("apps.analytics.urls")),
    path("api/v1/storefront/", include("apps.storefront.urls")),
    path("metrics", metrics_view, name="metrics"),  # internal only; blocked at Nginx
]

if settings.ADMIN_ENABLED:
    # Technical administration only. The business Super Admin Portal is the React app.
    urlpatterns.append(path(settings.ADMIN_URL, admin.site.urls))
