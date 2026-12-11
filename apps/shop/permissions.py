from django.contrib.auth import get_user_model
from django.db.models import Q

from apps.order.models import Order, OrderItem

User = get_user_model()


class ProductPermissionMixin:
    """
    Mixin to handle product access permissions.
    Provides methods to check if a user has access to products.
    """

    @staticmethod
    def user_has_product_access(user, product):
        """
        Check if a user has access to a product.

        Args:
            user: The user to check access for
            product: The product to check access to

        Returns:
            bool: True if user has access, False otherwise
        """
        # Anonymous users can only access free products
        if not user.is_authenticated:
            return product.is_free

        # Free products are accessible to all authenticated users
        if product.is_free:
            return True

        # Check if user has purchased the product
        return ProductPermissionMixin._user_has_purchased_product(user, product)

    @staticmethod
    def _user_has_purchased_product(user, product):
        """
        Check if a user has purchased a specific product.

        Args:
            user: The authenticated user
            product: The product to check

        Returns:
            bool: True if user has purchased the product, False otherwise
        """
        # Check for completed orders containing this product
        return OrderItem.objects.filter(
            order__user=user,
            product=product,
            order__status__in=[
                Order.OrderStatus.CONFIRMED,
                Order.OrderStatus.PROCESSING,
                Order.OrderStatus.SHIPPED,
                Order.OrderStatus.DELIVERED,
            ],
        ).exists()

    @staticmethod
    def filter_accessible_products(user, queryset):
        """
        Filter a product queryset to only include products the user has access to.

        Args:
            user: The user to filter for
            queryset: The product queryset to filter

        Returns:
            QuerySet: Filtered queryset containing only accessible products
        """
        if not user.is_authenticated:
            # Anonymous users can only see free products
            return queryset.filter(price=0)

        # Authenticated users can see free products and products they've purchased
        purchased_product_ids = OrderItem.objects.filter(
            order__user=user,
            order__status__in=[
                Order.OrderStatus.CONFIRMED,
                Order.OrderStatus.PROCESSING,
                Order.OrderStatus.SHIPPED,
                Order.OrderStatus.DELIVERED,
            ],
        ).values_list("product_id", flat=True)

        return queryset.filter(Q(price=0) | Q(id__in=purchased_product_ids))
