from django.db import transaction
from django.db.models import Case, When
from django.utils.translation import gettext_lazy as _
from django_filters.rest_framework import DjangoFilterBackend
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics, status
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from apps.order.mixins import AuthenticatedOrSessionPermission, SessionBasketMixin
from apps.order.models import Basket, BasketItem
from apps.order.serializers import BasketItemSerializer

from .filters import ProductFilter
from .models import Category, Product
from .serializers import AddToBasketSerializer, CategorySerializer, ProductDetailSerializer, ProductListSerializer


class ProductListView(generics.ListAPIView):
    """
    API endpoint for listing active products with filtering capabilities.
    """

    serializer_class = ProductListSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = ProductFilter
    search_fields = ["title", "sub_title", "description"]
    ordering_fields = ["title", "price", "created_at"]
    ordering = ["-created_at"]

    @swagger_auto_schema(
        responses={200: ProductListSerializer(many=True)},
        tags=["Shop"],
        operation_description="""
        Get list of active products with comprehensive filtering options.

        **Filtering Logic:**
        - Multiple categories: OR logic (products in ANY of the selected categories)
        - Multiple types: OR logic (products of ANY of the selected types)
        """,
        manual_parameters=[
            openapi.Parameter(
                name="type",
                in_=openapi.IN_QUERY,
                description="Filter by product type",
                type=openapi.TYPE_STRING,
                enum=["physical", "digital"],
                required=False,
            ),
            openapi.Parameter(
                name="category",
                in_=openapi.IN_QUERY,
                description="Filter by category IDs (comma-separated). Example: 1,2,3",
                type=openapi.TYPE_STRING,
                required=False,
            ),
            openapi.Parameter(
                name="created_at_after",
                in_=openapi.IN_QUERY,
                description="Filter products created after this date (format: YYYY-MM-DD)",
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=False,
            ),
            openapi.Parameter(
                name="created_at_before",
                in_=openapi.IN_QUERY,
                description="Filter products created before this date (format: YYYY-MM-DD)",
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=False,
            ),
            openapi.Parameter(
                name="final_price_min",
                in_=openapi.IN_QUERY,
                description="Minimum final price (after discounts) - integer",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
            openapi.Parameter(
                name="final_price_max",
                in_=openapi.IN_QUERY,
                description="Maximum final price (after discounts) - integer",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
            openapi.Parameter(
                name="search",
                in_=openapi.IN_QUERY,
                description="Search in title, subtitle, and description",
                type=openapi.TYPE_STRING,
                required=False,
            ),
            openapi.Parameter(
                name="ordering",
                in_=openapi.IN_QUERY,
                description="Order results by field (prefix with '-' for descending). Options: title, price, created_at",
                type=openapi.TYPE_STRING,
                enum=["title", "-title", "price", "-price", "created_at", "-created_at"],
                required=False,
            ),
        ],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        """
        Return only active products with related fields for better performance.
        """
        queryset = Product.objects.filter(is_active=True).select_related("category")

        # Handle final_price filtering
        final_price_min = self.request.GET.get("final_price_min")
        final_price_max = self.request.GET.get("final_price_max")

        if final_price_min or final_price_max:
            # Filter products based on final_price
            filtered_products = []
            for product in queryset:
                final_price = product.final_price

                # Check minimum price
                if final_price_min and final_price < int(final_price_min):
                    continue

                # Check maximum price
                if final_price_max and final_price > int(final_price_max):
                    continue

                filtered_products.append(product.id)

            # Return filtered queryset
            queryset = (
                Product.objects.filter(id__in=filtered_products).select_related("category")
                if filtered_products
                else Product.objects.none()
            )

        return queryset


class ProductDetailView(generics.RetrieveAPIView):
    """
    API endpoint for getting product details by ID.
    """

    serializer_class = ProductDetailSerializer
    lookup_field = "id"
    lookup_url_kwarg = "id"

    @swagger_auto_schema(
        responses={200: ProductDetailSerializer()},
        tags=["Shop"],
        operation_description="Get detailed information about a specific product",
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        """
        Return active products with related fields for better performance.
        """
        return Product.objects.filter(is_active=True).select_related("category")


class RelatedProductsView(generics.ListAPIView):
    """
    API endpoint for getting related products for a specific product.
    Shows last 5 products from the same category and similar price range, excluding the current product.
    """

    serializer_class = ProductListSerializer

    @swagger_auto_schema(
        responses={200: ProductListSerializer(many=True)},
        tags=["Shop"],
        operation_description="""
        Get related products for a specific product.

        **Logic:**
        - Prioritizes products from same category
        - If not enough products from same category, fills with products from similar price range
        - Excludes current product from results
        - Returns up to 5 related products

        **Use Cases:**
        - "You might also like" section on product detail page
        - Related products sidebar
        - Cross-selling recommendations
        """,
        manual_parameters=[
            openapi.Parameter(
                name="product_id",
                in_=openapi.IN_PATH,
                description="Product ID to find related products for",
                type=openapi.TYPE_INTEGER,
                required=True,
            )
        ],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        """
        Get related products based on category and price range, or return last 5 products.
        If category has less than 5 products, fill with products from similar price range.
        """
        product_id = self.kwargs.get("product_id")

        try:
            current_product = Product.objects.get(id=product_id, is_active=True)
        except Product.DoesNotExist:
            return Product.objects.none()

        # Start with active products, excluding the current product
        queryset = Product.objects.filter(is_active=True).exclude(id=product_id)

        # Get products with same category
        same_category_products = queryset.filter(category=current_product.category).order_by("-created_at")

        # Calculate price range for similar products (±20% of current product price)
        price_range_min = int(current_product.final_price * 0.8) if current_product.final_price else 0
        price_range_max = int(current_product.final_price * 1.2) if current_product.final_price else 0

        # Get products with similar price range (excluding same category products)
        similar_price_products = (
            queryset.exclude(category=current_product.category)
            .filter(price__gte=price_range_min, price__lte=price_range_max)
            .order_by("-created_at")
        )

        # Combine products from same category and similar price range
        related_products = list(same_category_products) + list(similar_price_products)

        # Remove duplicates while preserving order
        seen_ids = set()
        unique_related_products = []
        for product in related_products:
            if product.id not in seen_ids:
                unique_related_products.append(product)
                seen_ids.add(product.id)

        # If we have 5 or more related products, return first 5
        if len(unique_related_products) >= 5:
            queryset = unique_related_products[:5]
        else:
            # Get remaining products from other categories to fill up to 5
            other_products = queryset.exclude(id__in=[product.id for product in unique_related_products]).order_by(
                "-created_at"
            )

            remaining_needed = 5 - len(unique_related_products)

            # Combine related products with other products
            queryset = unique_related_products + list(other_products[:remaining_needed])

        # If queryset is a list (from combining), convert back to queryset for optimization
        if isinstance(queryset, list):
            # Get the IDs and create a new queryset
            product_ids = [product.id for product in queryset]
            queryset = Product.objects.filter(id__in=product_ids).select_related("category")

            # Preserve the order
            preserved = Case(*[When(pk=pk, then=pos) for pos, pk in enumerate(product_ids)])
            queryset = queryset.order_by(preserved)

        return queryset


class AddToBasketView(generics.CreateAPIView, SessionBasketMixin):
    """
    API endpoint for adding products to user's or session's basket.
    Supports both authenticated and anonymous users.
    """

    serializer_class = AddToBasketSerializer
    permission_classes = [AuthenticatedOrSessionPermission]

    @swagger_auto_schema(
        request_body=AddToBasketSerializer,
        responses={
            201: openapi.Response(
                description="Product successfully added/subtracted from basket",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "message": openapi.Schema(type=openapi.TYPE_STRING, description="Success message"),
                        "basket_item": openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            nullable=True,
                            description="Updated basket item (null if item was removed)",
                        ),
                        "basket_total_items": openapi.Schema(type=openapi.TYPE_INTEGER, description="Total items in basket"),
                        "basket_total_price": openapi.Schema(type=openapi.TYPE_INTEGER, description="Total price of basket"),
                    },
                ),
            ),
            400: openapi.Response(
                description="Validation error",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={"error": openapi.Schema(type=openapi.TYPE_STRING, description="Error message")},
                ),
            ),
            404: openapi.Response(description="Product not found"),
        },
        tags=["Shop"],
        operation_description="""
        Add or subtract a product from the user's or session's basket with comprehensive validation.

        **Access Requirements:**
        - User must be authenticated, OR
        - Request must include x-session-id header

        **Supports both authenticated and anonymous users:**
        - Authenticated users: Uses user account
        - Anonymous users: Uses session-based identification (requires x-session-id header)

        **Features:**
        - Add products to basket (increases quantity)
        - Subtract products from basket (decreases quantity)
        - Automatic item removal when quantity reaches 0
        - Stock validation for physical products
        - Duplicate item handling

        **Edge Cases Handled:**
        - Product availability check
        - Stock quantity validation for addition
        - Existing item validation for subtraction
        - Maximum quantity limits (1-100)
        - Physical vs Digital product validation
        - Subtraction validation (cannot subtract more than available)
        - Empty basket handling

        **Request Examples:**

        Add 2 items:
        ```json
        {
          "product_id": 1,
          "quantity": 2,
          "action": "add"
        }
        ```

        Subtract 1 item:
        ```json
        {
          "product_id": 1,
          "quantity": 1,
          "action": "subtract"
        }
        ```
        """,
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        """
        Add or subtract product from basket with comprehensive validation and edge case handling.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        product_id = serializer.validated_data["product_id"]
        quantity = serializer.validated_data["quantity"]
        action = serializer.validated_data["action"]

        # Get or create user's or session's active basket
        basket = self.get_or_create_basket(request)

        # Get the product
        product = Product.objects.get(id=product_id, is_active=True)

        # Check if item already exists in basket
        existing_item = basket.items.filter(product_id=product_id).first()

        if action == "subtract":
            # Handle subtraction
            if not existing_item:
                return Response(
                    {"error": _("Product is not in your basket.")},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            new_quantity = existing_item.quantity - quantity

            if new_quantity <= 0:
                # Remove item completely if quantity becomes 0 or negative
                existing_item.delete()
                action_message = "removed"
                basket_item = None
            else:
                # Update quantity
                existing_item.quantity = new_quantity
                existing_item.save()
                basket_item = existing_item
                action_message = "subtracted"
        else:
            # Handle addition
            if existing_item:
                # For digital products, prevent adding if already in basket
                if product.is_digital:
                    return Response(
                        {
                            "error": _(
                                "This digital product is already in your basket. Digital products can only be purchased once."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                # Update existing item quantity
                new_quantity = existing_item.quantity + quantity

                # Validate against stock for physical products
                if product.is_physical and product.quantity < new_quantity:
                    return Response(
                        {
                            "error": _(
                                "Cannot add more items. You already have {existing} in your basket, and only {available} are available in stock."
                            ).format(existing=existing_item.quantity, available=product.quantity)
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                existing_item.quantity = new_quantity
                existing_item.save()
                basket_item = existing_item
                action_message = "updated"
            else:
                # Create new basket item
                # For digital products, ensure quantity is 1
                if product.is_digital:
                    quantity = 1

                basket_item = BasketItem.objects.create(
                    basket=basket, product=product, type_item=BasketItem.ItemType.PRODUCT, quantity=quantity
                )
                action_message = "added"

        # Refresh basket to get updated totals
        basket.refresh_from_db()

        # Prepare response
        if basket_item:
            # Serialize the basket item for response
            basket_item_serializer = BasketItemSerializer(basket_item, context={"request": request})
            basket_item_data = basket_item_serializer.data
        else:
            # Item was removed
            basket_item_data = None

        return Response(
            {
                "message": _("Product successfully {action} from basket.").format(action=action_message),
                "basket_item": basket_item_data,
                "basket_total_items": basket.total_items,
                "basket_total_price": basket.total_price,
            },
            status=status.HTTP_201_CREATED,
        )


class CategoryListView(generics.ListAPIView):
    """
    API endpoint for listing active shop categories with search and ordering capabilities.
    """

    serializer_class = CategorySerializer
    filter_backends = [OrderingFilter, SearchFilter]
    ordering_fields = ["title", "created_at"]
    ordering = ["title"]
    search_fields = ["title"]

    @swagger_auto_schema(
        responses={200: CategorySerializer(many=True)},
        tags=["Shop"],
        operation_description="""
        Get list of active shop categories with search and ordering options.
        """,
        manual_parameters=[
            openapi.Parameter(
                name="search",
                in_=openapi.IN_QUERY,
                description="Search in category title",
                type=openapi.TYPE_STRING,
                required=False,
            ),
            openapi.Parameter(
                name="ordering",
                in_=openapi.IN_QUERY,
                description="Order results by field (prefix with '-' for descending). Options: title, created_at",
                type=openapi.TYPE_STRING,
                enum=["title", "-title", "created_at", "-created_at"],
                required=False,
            ),
        ],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        """
        Return only active categories with related fields for better performance.
        """
        return Category.objects.filter(is_active=True).select_related("parent")
