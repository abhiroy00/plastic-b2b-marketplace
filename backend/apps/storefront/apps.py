from django.apps import AppConfig


class StorefrontConfig(AppConfig):
    """Public, read-only marketplace API (D-13 revised 2026-12-05): the PolyNexus storefront
    that anonymous visitors browse. Owns no models; it reads catalog, inventory, seller and
    review data through public selectors and exposes it through allow-listed serializers."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.storefront"
    verbose_name = "Storefront"
