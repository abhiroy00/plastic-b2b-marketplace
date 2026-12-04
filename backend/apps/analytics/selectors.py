"""Phase 13 FR-ADM-01: KPI dashboards and reports, derived read-only from
existing data - no new models. ``revenue`` is a dev-stage approximation
(same honesty standard as D-02's GST placeholder): the sum of ``total_amount``
for orders that have had payment confirmed and were never cancelled, not a
reconciled accounting figure."""

from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, DecimalField, QuerySet, Sum
from django.db.models.functions import Coalesce, TruncMonth
from django.utils import timezone

from apps.orders.models import Order, OrderStatus
from apps.requirements.models import Requirement, RequirementStatus
from apps.sellers.models import SellerProfile, SellerVerificationStatus

_MONTHS_OF_TREND = 6


def _revenue_queryset(orders: QuerySet[Order]) -> QuerySet[Order]:
    return orders.filter(payment_confirmed_at__isnull=False).exclude(status=OrderStatus.CANCELLED)


def _orders_by_status(orders: QuerySet[Order]) -> dict[str, int]:
    counts = dict.fromkeys(OrderStatus.values, 0)
    for row in orders.values("status").annotate(count=Count("id")):
        counts[row["status"]] = row["count"]
    return counts


def _monthly_revenue(orders: QuerySet[Order]) -> list[dict]:
    since = (timezone.now() - timedelta(days=30 * _MONTHS_OF_TREND)).replace(day=1)
    rows = (
        _revenue_queryset(orders)
        .filter(payment_confirmed_at__gte=since)
        .annotate(month=TruncMonth("payment_confirmed_at"))
        .values("month")
        .annotate(revenue=Coalesce(Sum("total_amount"), Decimal("0"), output_field=DecimalField()))
        .order_by("month")
    )
    return [{"month": row["month"].strftime("%Y-%m"), "revenue": row["revenue"]} for row in rows]


def kpis_for_orders(orders: QuerySet[Order]) -> dict:
    """The shared shape behind both the admin and seller KPI endpoints -
    scoped by whichever ``orders`` queryset the caller already owns (via the
    existing ``orders_for_admin``/``orders_for_seller`` selectors)."""
    total_revenue = _revenue_queryset(orders).aggregate(
        total=Coalesce(Sum("total_amount"), Decimal("0"), output_field=DecimalField())
    )["total"]
    return {
        "total_orders": orders.count(),
        "total_revenue": total_revenue,
        "orders_by_status": _orders_by_status(orders),
        "monthly_revenue": _monthly_revenue(orders),
    }


def admin_platform_kpis() -> dict:
    """Platform-wide figures that aren't order-scoped - admin only."""
    return {
        "active_sellers_count": SellerProfile.objects.filter(
            status=SellerVerificationStatus.APPROVED
        ).count(),
        "pending_rfqs_count": Requirement.objects.filter(
            status=RequirementStatus.SUBMITTED
        ).count(),
    }
