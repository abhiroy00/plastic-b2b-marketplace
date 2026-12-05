"""Read-only queries behind the public storefront.

Everything here starts from ``listings_for_catalog()`` - approved, active listings of an
approved, non-suspended seller for an active grade/category - so a pending, rejected,
suspended or deactivated offer can never reach an anonymous visitor.
"""

from decimal import Decimal

from django.db.models import (
    Avg,
    CharField,
    Count,
    DecimalField,
    Exists,
    F,
    IntegerField,
    Max,
    Min,
    OuterRef,
    Q,
    QuerySet,
    Subquery,
    Sum,
    Value,
)
from django.db.models.functions import Coalesce

from apps.catalog.models import MaterialCategory, MaterialGrade, MaterialSpecification
from apps.inventory.models import ListingStatus, SellerListing
from apps.inventory.selectors import listings_for_catalog
from apps.orders.models import OrderStatus
from apps.organizations.models import MembershipRole, OrganizationMembership
from apps.reviews.models import Review
from apps.sellers.models import SellerProfile, SellerVerificationStatus

# A listing joined from a grade/category counts only when it is publicly visible.
_PUBLIC_LISTING = Q(
    listings__status=ListingStatus.APPROVED,
    listings__is_active=True,
    listings__seller_profile__status=SellerVerificationStatus.APPROVED,
)

# Stock at or above this many multiples of the MOQ is shown as "In stock"; anything
# above zero but below it is "Limited". The exact quantity is never published.
IN_STOCK_MOQ_MULTIPLE = Decimal("10")

GRADE_ORDERINGS = {
    "relevance": ["-seller_count", "category__name", "name"],
    "price_asc": [F("min_price").asc(nulls_last=True), "name"],
    "price_desc": [F("max_price").desc(nulls_last=True), "name"],
    "rating": [F("avg_rating").desc(nulls_last=True), "-seller_count", "name"],
    "sellers": ["-seller_count", "name"],
    "newest": ["-created_at"],
}

SELLER_ORDERINGS = {
    "rating": [F("seller_rating").desc(nulls_last=True), "price_per_kg"],
    "price": ["price_per_kg", F("seller_rating").desc(nulls_last=True)],
    "moq": ["moq_kg", "price_per_kg"],
    "lead_time": ["lead_time_days", "price_per_kg"],
}


def _visible_reviews() -> QuerySet[Review]:
    return Review.objects.filter(is_hidden=False)


def _owner_public_id_subquery(organization_ref: str) -> Subquery:
    """Public ID (CUxxxxx/SLxxxx) of the organisation's owner - the only identity the
    storefront ever shows for a party."""
    owners = OrganizationMembership.objects.filter(
        organization_id=OuterRef(organization_ref), role=MembershipRole.OWNER
    ).order_by("created_at")
    return Subquery(owners.values("user__public_id")[:1], output_field=CharField())


def public_categories() -> QuerySet[MaterialCategory]:
    grade_count = (
        MaterialGrade.objects.filter(category=OuterRef("pk"), is_active=True)
        .order_by()
        .values("category")
        .annotate(n=Count("pk"))
        .values("n")
    )
    return (
        MaterialCategory.objects.filter(is_active=True)
        .annotate(
            grade_count=Coalesce(Subquery(grade_count, output_field=IntegerField()), 0),
            seller_count=Count(
                "grades__listings__seller_profile",
                filter=Q(grades__is_active=True)
                & Q(grades__listings__status=ListingStatus.APPROVED)
                & Q(grades__listings__is_active=True)
                & Q(grades__listings__seller_profile__status=SellerVerificationStatus.APPROVED),
                distinct=True,
            ),
            min_price=Min(
                "grades__listings__price_per_kg",
                filter=Q(grades__is_active=True)
                & Q(grades__listings__status=ListingStatus.APPROVED)
                & Q(grades__listings__is_active=True)
                & Q(grades__listings__seller_profile__status=SellerVerificationStatus.APPROVED),
            ),
        )
        .order_by("name")
    )


def public_grades() -> QuerySet[MaterialGrade]:
    """Active grades of active categories, each annotated with its public offer
    statistics (seller count, price range, lowest MOQ, total stock, verified rating)."""
    rating = (
        _visible_reviews()
        .filter(order__listing__grade=OuterRef("pk"))
        .order_by()
        .values("order__listing__grade")
        .annotate(avg=Avg("rating"))
        .values("avg")
    )
    review_count = (
        _visible_reviews()
        .filter(order__listing__grade=OuterRef("pk"))
        .order_by()
        .values("order__listing__grade")
        .annotate(n=Count("pk"))
        .values("n")
    )
    completed_orders = (
        SellerListing.objects.filter(grade=OuterRef("pk"))
        .order_by()
        .values("grade")
        .annotate(n=Count("orders", filter=Q(orders__status=OrderStatus.COMPLETED)))
        .values("n")
    )
    return (
        MaterialGrade.objects.filter(is_active=True, category__is_active=True)
        .select_related("category")
        .prefetch_related("specifications__attribute")
        .annotate(
            seller_count=Count("listings__seller_profile", filter=_PUBLIC_LISTING, distinct=True),
            min_price=Min("listings__price_per_kg", filter=_PUBLIC_LISTING),
            max_price=Max("listings__price_per_kg", filter=_PUBLIC_LISTING),
            min_moq_kg=Min("listings__moq_kg", filter=_PUBLIC_LISTING),
            stock_kg=Coalesce(
                Sum("listings__inventory__quantity_available_kg", filter=_PUBLIC_LISTING),
                Value(Decimal("0")),
                output_field=DecimalField(max_digits=16, decimal_places=3),
            ),
            avg_rating=Subquery(rating, output_field=DecimalField(max_digits=3, decimal_places=2)),
            review_count=Coalesce(Subquery(review_count, output_field=IntegerField()), 0),
            completed_orders=Coalesce(Subquery(completed_orders, output_field=IntegerField()), 0),
        )
    )


def filter_public_grades(qs: QuerySet[MaterialGrade], params) -> QuerySet[MaterialGrade]:
    """Apply storefront filters from query parameters. Unknown/invalid values are ignored
    rather than erroring, so a hand-edited URL still renders a page."""
    category = params.get("category")
    if category:
        qs = qs.filter(category__slug=category)

    query = (params.get("q") or "").strip()
    if query:
        qs = qs.filter(
            Q(name__icontains=query)
            | Q(code__icontains=query)
            | Q(description__icontains=query)
            | Q(category__name__icontains=query)
        )

    min_price = _decimal(params.get("min_price"))
    max_price = _decimal(params.get("max_price"))
    if min_price is not None:
        qs = qs.filter(max_price__gte=min_price)
    if max_price is not None:
        qs = qs.filter(min_price__lte=max_price)

    if params.get("in_stock") in {"1", "true", "True"}:
        qs = qs.filter(stock_kg__gt=0)
    if params.get("listed") in {"1", "true", "True"}:
        qs = qs.filter(seller_count__gt=0)

    min_rating = _decimal(params.get("min_rating"))
    if min_rating is not None:
        qs = qs.filter(avg_rating__gte=min_rating)

    if params.get("has_tds") in {"1", "true", "True"}:
        qs = qs.exclude(tds_file="").exclude(tds_file__isnull=True)

    state = (params.get("state") or "").strip()
    if state:
        in_state = listings_for_catalog().filter(
            seller_profile__organization__profile__registered_state__iexact=state
        )
        qs = qs.filter(id__in=in_state.values("grade_id"))

    numeric_attribute = params.get("num_attr")
    if numeric_attribute:
        num_min = _decimal(params.get("num_min"))
        num_max = _decimal(params.get("num_max"))
        specs = MaterialSpecification.objects.filter(attribute_id=numeric_attribute)
        if num_min is not None:
            specs = specs.filter(value_number__gte=num_min)
        if num_max is not None:
            specs = specs.filter(value_number__lte=num_max)
        if num_min is not None or num_max is not None:
            qs = qs.filter(id__in=specs.values("grade_id"))

    text_attribute = params.get("text_attr")
    text_values = [v for v in (params.get("text_value") or "").split(",") if v.strip()]
    if text_attribute and text_values:
        specs = MaterialSpecification.objects.filter(
            attribute_id=text_attribute, value_text__in=[v.strip() for v in text_values]
        )
        qs = qs.filter(id__in=specs.values("grade_id"))

    ordering = GRADE_ORDERINGS.get(params.get("ordering") or "", GRADE_ORDERINGS["relevance"])
    return qs.order_by(*ordering)


def category_facets(category: MaterialCategory) -> dict:
    """Filter options for one category page, all derived from data (never hard-coded):
    numeric spec ranges, text spec values, seller states and the price range."""
    grades = MaterialGrade.objects.filter(category=category, is_active=True)
    specs = MaterialSpecification.objects.filter(grade__in=grades, attribute__is_active=True)

    numeric = (
        specs.filter(value_number__isnull=False)
        .values("attribute_id", "attribute__name", "attribute__unit")
        .annotate(min=Min("value_number"), max=Max("value_number"), grades=Count("grade"))
        .order_by("attribute__name")
    )
    text_rows = (
        specs.filter(value_number__isnull=True)
        .exclude(value_text="")
        .values("attribute_id", "attribute__name", "value_text")
        .annotate(grades=Count("grade"))
        .order_by("attribute__name", "-grades", "value_text")
    )
    text: dict[str, dict] = {}
    for row in text_rows:
        entry = text.setdefault(
            str(row["attribute_id"]),
            {"attribute_id": row["attribute_id"], "name": row["attribute__name"], "values": []},
        )
        if len(entry["values"]) < 12:
            entry["values"].append({"value": row["value_text"], "grades": row["grades"]})

    listings = listings_for_catalog().filter(grade__category=category)
    states = (
        listings.exclude(seller_profile__organization__profile__registered_state="")
        .exclude(seller_profile__organization__profile__registered_state__isnull=True)
        .values(state=F("seller_profile__organization__profile__registered_state"))
        .annotate(sellers=Count("seller_profile", distinct=True))
        .order_by("state")
    )
    price = listings.aggregate(min=Min("price_per_kg"), max=Max("price_per_kg"))
    return {
        "numeric_attributes": [
            {
                "attribute_id": row["attribute_id"],
                "name": row["attribute__name"],
                "unit": row["attribute__unit"],
                "min": row["min"],
                "max": row["max"],
                "grades": row["grades"],
            }
            for row in numeric
        ],
        "text_attributes": list(text.values()),
        "states": list(states),
        "price_min": price["min"],
        "price_max": price["max"],
    }


def _seller_rating_subqueries(profile_ref: str) -> dict:
    base = (
        _visible_reviews()
        .filter(order__seller_profile=OuterRef(profile_ref))
        .order_by()
        .values("order__seller_profile")
    )
    completed = (
        SellerProfile.objects.filter(pk=OuterRef(profile_ref))
        .annotate(n=Count("orders", filter=Q(orders__status=OrderStatus.COMPLETED)))
        .values("n")
    )
    return {
        "seller_rating": Subquery(
            base.annotate(avg=Avg("rating")).values("avg"),
            output_field=DecimalField(max_digits=3, decimal_places=2),
        ),
        "seller_review_count": Coalesce(
            Subquery(base.annotate(n=Count("pk")).values("n"), output_field=IntegerField()), 0
        ),
        "seller_completed_orders": Coalesce(Subquery(completed, output_field=IntegerField()), 0),
    }


def public_offers_for_grade(grade: MaterialGrade, ordering: str | None) -> QuerySet[SellerListing]:
    """The compare-sellers table for one grade."""
    qs = (
        listings_for_catalog()
        .filter(grade=grade)
        .select_related("inventory", "seller_profile__organization__profile")
        .annotate(
            seller_public_id=_owner_public_id_subquery("seller_profile__organization_id"),
            **_seller_rating_subqueries("seller_profile_id"),
        )
    )
    return qs.order_by(*SELLER_ORDERINGS.get(ordering or "", SELLER_ORDERINGS["rating"]))


def public_reviews_for_grade(grade: MaterialGrade) -> QuerySet[Review]:
    return (
        _visible_reviews()
        .filter(order__listing__grade=grade)
        .select_related("order")
        .annotate(
            customer_public_id=_owner_public_id_subquery("order__customer_organization_id"),
            seller_public_id=_owner_public_id_subquery("order__seller_profile__organization_id"),
        )
        .order_by("-created_at")
    )


def grade_rating_distribution(grade: MaterialGrade) -> dict[int, int]:
    rows = (
        _visible_reviews()
        .filter(order__listing__grade=grade)
        .values("rating")
        .annotate(n=Count("pk"))
    )
    counts = dict.fromkeys(range(5, 0, -1), 0)
    for row in rows:
        counts[row["rating"]] = row["n"]
    return counts


def top_public_sellers() -> QuerySet[SellerProfile]:
    has_public_listing = listings_for_catalog().filter(seller_profile=OuterRef("pk"))
    return (
        SellerProfile.objects.filter(status=SellerVerificationStatus.APPROVED)
        .filter(Exists(has_public_listing))
        .select_related("organization__profile")
        .annotate(
            seller_public_id=_owner_public_id_subquery("organization_id"),
            **_seller_rating_subqueries("pk"),
        )
        .order_by(F("seller_rating").desc(nulls_last=True), "-seller_completed_orders", "pk")
    )


def categories_dealt_in(profiles: list[SellerProfile]) -> dict:
    rows = (
        listings_for_catalog()
        .filter(seller_profile__in=profiles)
        .values("seller_profile_id", "grade__category__name")
        .distinct()
        .order_by("grade__category__name")
    )
    result: dict = {}
    for row in rows:
        result.setdefault(row["seller_profile_id"], []).append(row["grade__category__name"])
    return result


def stock_status(listing: SellerListing) -> str:
    inventory = getattr(listing, "inventory", None)
    available = inventory.quantity_available_kg if inventory else Decimal("0")
    if available <= 0:
        return "out_of_stock"
    if available >= listing.moq_kg * IN_STOCK_MOQ_MULTIPLE:
        return "in_stock"
    return "limited"


def _decimal(value) -> Decimal | None:
    if value in (None, ""):
        return None
    try:
        return Decimal(str(value))
    except (ArithmeticError, ValueError):
        return None
