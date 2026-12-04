"""Phase 13 FR-ADM-01: CSV order export. D-05: the admin export includes both
organisation names (an admin already sees both, per every other admin
serializer); the seller export includes the customer's organisation name only
(the existing ``SellerOrderSerializer`` boundary) - never a phone, email or
other contact detail."""

import csv

from django.db.models import QuerySet
from django.http import HttpResponse

from apps.orders.models import Order

_ADMIN_COLUMNS = [
    ("public_id", "Order"),
    ("customer_organization.name", "Customer"),
    ("seller_profile.organization.name", "Seller"),
    ("listing.grade.name", "Grade"),
    ("quantity_kg", "Quantity (kg)"),
    ("price_per_kg", "Price/kg"),
    ("total_amount", "Total"),
    ("status", "Status"),
    ("created_at", "Created"),
]

_SELLER_COLUMNS = [
    ("public_id", "Order"),
    ("customer_organization.name", "Customer"),
    ("listing.grade.name", "Grade"),
    ("quantity_kg", "Quantity (kg)"),
    ("price_per_kg", "Price/kg"),
    ("total_amount", "Total"),
    ("status", "Status"),
    ("created_at", "Created"),
]


def _resolve(order: Order, path: str):
    value = order
    for part in path.split("."):
        value = getattr(value, part)
    return value


def _write_csv(orders: QuerySet[Order], columns: list[tuple[str, str]]) -> HttpResponse:
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="orders.csv"'
    writer = csv.writer(response)
    writer.writerow(label for _, label in columns)
    for order in orders:
        writer.writerow(_resolve(order, path) for path, _ in columns)
    return response


def orders_csv_for_admin(orders: QuerySet[Order]) -> HttpResponse:
    return _write_csv(
        orders.select_related(
            "customer_organization", "seller_profile__organization", "listing__grade"
        ),
        _ADMIN_COLUMNS,
    )


def orders_csv_for_seller(orders: QuerySet[Order]) -> HttpResponse:
    return _write_csv(
        orders.select_related("customer_organization", "listing__grade"), _SELLER_COLUMNS
    )
