from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

from . import views

urlpatterns = [
    path("health/", views.HealthView.as_view(), name="health"),
    path("ready/", views.ReadyView.as_view(), name="ready"),
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path("docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
    path("redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    path("portals/customer/", views.CustomerPortalAccessView.as_view(), name="portal-customer"),
    path("portals/seller/", views.SellerPortalAccessView.as_view(), name="portal-seller"),
    path("portals/admin/", views.AdminPortalAccessView.as_view(), name="portal-admin"),
]
