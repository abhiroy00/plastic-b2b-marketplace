"""Public storefront serializers - explicit allow-lists only.

What an anonymous visitor may see (D-13 revised, D-05): catalog data, offer terms (price,
MOQ, packaging, lead time, stock *status*), seller **public ID**, city/state, verification
and rating. Never: organisation names, contact details, GST/PAN, addresses, bank or KYC
data, exact stock quantities, or any internal UUID that identifies a party.
"""

from django.core.exceptions import ObjectDoesNotExist
from rest_framework import serializers

from apps.catalog.models import MaterialCategory, MaterialGrade, MaterialSpecification
from apps.inventory.models import SellerListing
from apps.reviews.models import Review
from apps.sellers.models import SellerProfile

from .selectors import stock_status


def _location(organization) -> tuple[str, str]:
    try:
        profile = organization.profile
    except ObjectDoesNotExist:
        return "", ""
    return profile.registered_city, profile.registered_state


def _since_year(profile: SellerProfile) -> int:
    return (profile.reviewed_at or profile.created_at).year


class PublicCategorySerializer(serializers.ModelSerializer):
    grade_count = serializers.IntegerField(read_only=True)
    seller_count = serializers.IntegerField(read_only=True)
    min_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, read_only=True, allow_null=True
    )

    class Meta:
        model = MaterialCategory
        fields = ["id", "name", "slug", "description", "grade_count", "seller_count", "min_price"]
        read_only_fields = fields


class PublicSpecificationSerializer(serializers.ModelSerializer):
    attribute_id = serializers.UUIDField(source="attribute.id", read_only=True)
    name = serializers.CharField(source="attribute.name", read_only=True)
    unit = serializers.CharField(source="attribute.unit", read_only=True)

    class Meta:
        model = MaterialSpecification
        fields = ["attribute_id", "name", "unit", "value_text", "value_number"]
        read_only_fields = fields


class PublicGradeSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    category_slug = serializers.CharField(source="category.slug", read_only=True)
    specifications = PublicSpecificationSerializer(many=True, read_only=True)
    seller_count = serializers.IntegerField(read_only=True)
    min_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, read_only=True, allow_null=True
    )
    max_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, read_only=True, allow_null=True
    )
    min_moq_kg = serializers.DecimalField(
        max_digits=12, decimal_places=3, read_only=True, allow_null=True
    )
    in_stock = serializers.SerializerMethodField()
    avg_rating = serializers.DecimalField(
        max_digits=3, decimal_places=2, read_only=True, allow_null=True
    )
    review_count = serializers.IntegerField(read_only=True)
    completed_orders = serializers.IntegerField(read_only=True)
    has_tds = serializers.SerializerMethodField()
    has_sds = serializers.SerializerMethodField()

    class Meta:
        model = MaterialGrade
        fields = [
            "id",
            "name",
            "code",
            "description",
            "category",
            "category_name",
            "category_slug",
            "specifications",
            "seller_count",
            "min_price",
            "max_price",
            "min_moq_kg",
            "in_stock",
            "avg_rating",
            "review_count",
            "completed_orders",
            "has_tds",
            "has_sds",
            "created_at",
        ]
        read_only_fields = fields

    def get_in_stock(self, obj) -> bool:
        return bool(getattr(obj, "stock_kg", 0))

    def get_has_tds(self, obj) -> bool:
        return bool(obj.tds_file)

    def get_has_sds(self, obj) -> bool:
        return bool(obj.sds_file)


class PublicOfferSerializer(serializers.ModelSerializer):
    """One row of the compare-sellers table. ``id`` is the *offer* (listing) ID, which a
    signed-in customer sends back to request a quote from this seller (Booking Mode B)."""

    seller_public_id = serializers.CharField(read_only=True)
    seller_since = serializers.SerializerMethodField()
    seller_city = serializers.SerializerMethodField()
    seller_state = serializers.SerializerMethodField()
    seller_rating = serializers.DecimalField(
        max_digits=3, decimal_places=2, read_only=True, allow_null=True
    )
    seller_review_count = serializers.IntegerField(read_only=True)
    seller_completed_orders = serializers.IntegerField(read_only=True)
    kyc_verified = serializers.SerializerMethodField()
    stock_status = serializers.SerializerMethodField()

    class Meta:
        model = SellerListing
        fields = [
            "id",
            "seller_public_id",
            "seller_since",
            "seller_city",
            "seller_state",
            "seller_rating",
            "seller_review_count",
            "seller_completed_orders",
            "kyc_verified",
            "price_per_kg",
            "display_unit",
            "moq_kg",
            "packaging",
            "lead_time_days",
            "stock_status",
        ]
        read_only_fields = fields

    def get_seller_since(self, obj) -> int:
        return _since_year(obj.seller_profile)

    def get_seller_city(self, obj) -> str:
        return _location(obj.seller_profile.organization)[0]

    def get_seller_state(self, obj) -> str:
        return _location(obj.seller_profile.organization)[1]

    def get_kyc_verified(self, obj) -> bool:
        # Only approved sellers ever reach the storefront selectors.
        return True

    def get_stock_status(self, obj) -> str:
        return stock_status(obj)


class PublicReviewSerializer(serializers.ModelSerializer):
    order_public_id = serializers.CharField(source="order.public_id", read_only=True)
    customer_public_id = serializers.CharField(read_only=True)
    seller_public_id = serializers.CharField(read_only=True)

    class Meta:
        model = Review
        fields = [
            "id",
            "rating",
            "comment",
            "order_public_id",
            "customer_public_id",
            "seller_public_id",
            "created_at",
        ]
        read_only_fields = fields


class PublicSellerSerializer(serializers.ModelSerializer):
    """A seller card. ``categories`` is filled in by the view from one grouped query."""

    seller_public_id = serializers.CharField(read_only=True)
    since = serializers.SerializerMethodField()
    city = serializers.SerializerMethodField()
    state = serializers.SerializerMethodField()
    rating = serializers.DecimalField(
        source="seller_rating", max_digits=3, decimal_places=2, read_only=True, allow_null=True
    )
    review_count = serializers.IntegerField(source="seller_review_count", read_only=True)
    completed_orders = serializers.IntegerField(source="seller_completed_orders", read_only=True)
    categories = serializers.SerializerMethodField()

    class Meta:
        model = SellerProfile
        fields = [
            "seller_public_id",
            "since",
            "city",
            "state",
            "rating",
            "review_count",
            "completed_orders",
            "categories",
        ]
        read_only_fields = fields

    def get_since(self, obj) -> int:
        return _since_year(obj)

    def get_city(self, obj) -> str:
        return _location(obj.organization)[0]

    def get_state(self, obj) -> str:
        return _location(obj.organization)[1]

    def get_categories(self, obj) -> list[str]:
        return self.context.get("categories", {}).get(obj.pk, [])


class FacetNumericSerializer(serializers.Serializer):
    attribute_id = serializers.UUIDField()
    name = serializers.CharField()
    unit = serializers.CharField(allow_blank=True)
    min = serializers.DecimalField(max_digits=12, decimal_places=4)
    max = serializers.DecimalField(max_digits=12, decimal_places=4)
    grades = serializers.IntegerField()


class FacetValueSerializer(serializers.Serializer):
    value = serializers.CharField()
    grades = serializers.IntegerField()


class FacetTextSerializer(serializers.Serializer):
    attribute_id = serializers.UUIDField()
    name = serializers.CharField()
    values = FacetValueSerializer(many=True)


class FacetStateSerializer(serializers.Serializer):
    state = serializers.CharField()
    sellers = serializers.IntegerField()


class CategoryFacetsSerializer(serializers.Serializer):
    numeric_attributes = FacetNumericSerializer(many=True)
    text_attributes = FacetTextSerializer(many=True)
    states = FacetStateSerializer(many=True)
    price_min = serializers.DecimalField(max_digits=12, decimal_places=2, allow_null=True)
    price_max = serializers.DecimalField(max_digits=12, decimal_places=2, allow_null=True)


class GradeRatingSummarySerializer(serializers.Serializer):
    avg_rating = serializers.DecimalField(max_digits=3, decimal_places=2, allow_null=True)
    review_count = serializers.IntegerField()
    distribution = serializers.DictField(child=serializers.IntegerField())
