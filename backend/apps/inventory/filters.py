import django_filters

from .models import SellerListing


class ListingFilter(django_filters.FilterSet):
    category = django_filters.UUIDFilter(field_name="grade__category_id")
    min_price = django_filters.NumberFilter(field_name="price_per_kg", lookup_expr="gte")
    max_price = django_filters.NumberFilter(field_name="price_per_kg", lookup_expr="lte")
    state = django_filters.CharFilter(
        field_name="seller_profile__organization__profile__registered_state", lookup_expr="iexact"
    )
    city = django_filters.CharFilter(
        field_name="seller_profile__organization__profile__registered_city", lookup_expr="iexact"
    )
    attribute = django_filters.UUIDFilter(method="filter_attribute")
    min_value = django_filters.NumberFilter(method="noop")
    max_value = django_filters.NumberFilter(method="noop")

    class Meta:
        model = SellerListing
        fields = ["grade", "category", "min_price", "max_price", "state", "city"]

    def noop(self, queryset, name, value):
        return queryset

    def filter_attribute(self, queryset, name, value):
        """Filter by a grade specification's numeric value, e.g. an MFI range
        (FR-CAT-04): ?attribute=<id>&min_value=1&max_value=5."""
        lookup = {"grade__specifications__attribute_id": value}
        min_value = self.data.get("min_value")
        max_value = self.data.get("max_value")
        if min_value is not None:
            lookup["grade__specifications__value_number__gte"] = min_value
        if max_value is not None:
            lookup["grade__specifications__value_number__lte"] = max_value
        return queryset.filter(**lookup)
