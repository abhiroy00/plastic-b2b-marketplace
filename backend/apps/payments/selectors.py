from decimal import Decimal

from django.db.models import QuerySet

from apps.core.services import get_platform_setting, set_platform_setting

from .models import Invoice, Payment, SellerPayout

DEFAULT_GST_PERCENT = Decimal("18.00")
DEFAULT_COMMISSION_PERCENT = Decimal("5.00")


def gst_percent() -> Decimal:
    """D-02: flat, configurable rate - a development-phase placeholder, not
    real tax advice."""
    return Decimal(str(get_platform_setting("gst_percent", str(DEFAULT_GST_PERCENT))))


def commission_percent() -> Decimal:
    """D-04: flat, configurable rate, platform-wide."""
    return Decimal(str(get_platform_setting("commission_percent", str(DEFAULT_COMMISSION_PERCENT))))


def set_gst_percent(value: Decimal) -> None:
    set_platform_setting(
        "gst_percent",
        str(value),
        description="GST % applied to invoices (D-02 - placeholder pending real tax advice)",
    )


def set_commission_percent(value: Decimal) -> None:
    set_platform_setting(
        "commission_percent",
        str(value),
        description="Platform commission % charged per order (D-04)",
    )


def payments_for_admin() -> QuerySet[Payment]:
    return Payment.objects.select_related("order")


def payouts_for_admin() -> QuerySet[SellerPayout]:
    return SellerPayout.objects.select_related("order", "seller_profile__organization")


def invoice_for_order(order) -> Invoice | None:
    return Invoice.objects.filter(order=order).first()
