from django_filters import rest_framework as filters

from .models import Product


class ProductFilter(filters.FilterSet):
    """
    Filter set for product list view
    """

    created_at = filters.DateFromToRangeFilter(help_text="Filter by creation date range (format: YYYY-MM-DD)")
    category = filters.BaseInFilter(
        field_name="category__id", help_text="Filter by category IDs (comma-separated). Example: 1,2,3"
    )
    type = filters.ChoiceFilter(choices=Product.ProductType.choices, help_text="Filter by product type")

    class Meta:
        model = Product
        fields = ["type", "category", "created_at"]
