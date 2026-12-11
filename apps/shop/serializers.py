import os

from django.contrib.contenttypes.models import ContentType
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from apps.base.models import Favorite
from apps.order.models import Basket
from apps.order.services import BasketService

from .models import Category, Product
from .permissions import ProductPermissionMixin


class ProductListSerializer(serializers.ModelSerializer):
    """
    Serializer for product list API - returns basic product information
    """

    final_price = serializers.ReadOnlyField()
    has_discount = serializers.ReadOnlyField()
    image_url = serializers.SerializerMethodField()
    has_access = serializers.SerializerMethodField()
    is_in_basket = serializers.SerializerMethodField()
    quantity_in_basket = serializers.SerializerMethodField()
    has_bought = serializers.SerializerMethodField()
    is_favorite = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id",
            "title",
            "sub_title",
            "slug",
            "image_url",
            "price",
            "quantity",
            "type",
            "final_price",
            "has_discount",
            "has_access",
            "is_in_basket",
            "quantity_in_basket",
            "has_bought",
            "is_favorite",
        ]
        read_only_fields = [
            "id",
            "final_price",
            "has_discount",
            "image_url",
            "has_access",
            "is_in_basket",
            "quantity_in_basket",
            "has_bought",
            "is_favorite",
        ]

    def get_image_url(self, obj):
        """Return full URL for product image"""
        if obj.image:
            request = self.context.get("request")
            if request:
                return request.build_absolute_uri(obj.image.url)
            return obj.image.url
        return None

    def get_has_access(self, obj):
        """
        Check if the current user has access to this product.
        """
        request = self.context.get("request")
        if not request:
            return False

        return ProductPermissionMixin.user_has_product_access(request.user, obj)

    def get_is_in_basket(self, obj):
        """
        Check if the product is in the user's basket.
        Works for both authenticated and anonymous users.
        """
        request = self.context.get("request")
        if not request:
            return False

        try:
            if request.user.is_authenticated:
                # For authenticated users, check their basket
                basket = Basket.objects.get(user=request.user, is_active=True)
            else:
                # For anonymous users, check session-based basket
                session_id = BasketService.get_session_id(request)
                if not session_id:
                    return False
                basket = Basket.objects.get(session_id=session_id, is_active=True)

            # Check if product exists in basket
            return basket.items.filter(product=obj).exists()
        except Basket.DoesNotExist:
            return False

    def get_quantity_in_basket(self, obj):
        """
        Get the quantity of this product in the user's basket.
        Works for both authenticated and anonymous users.
        """
        request = self.context.get("request")
        if not request:
            return 0

        try:
            if request.user.is_authenticated:
                # For authenticated users, check their basket
                basket = Basket.objects.get(user=request.user, is_active=True)
            else:
                # For anonymous users, check session-based basket
                session_id = BasketService.get_session_id(request)
                if not session_id:
                    return 0
                basket = Basket.objects.get(session_id=session_id, is_active=True)

            # Get quantity from basket item
            basket_item = basket.items.filter(product=obj).first()
            return basket_item.quantity if basket_item else 0
        except Basket.DoesNotExist:
            return 0

    def get_has_bought(self, obj):
        """
        Check if the user has bought this product before.
        Only works for authenticated users.
        """
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False

        return ProductPermissionMixin._user_has_purchased_product(request.user, obj)

    def get_is_favorite(self, obj):
        """
        Check if the current user has favorited this product.
        Returns:
        - None: if user is not authenticated
        - True: if user has favorited the product
        - False: if user hasn't favorited the product
        """
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None

        # Use the new unified Favorite model
        content_type = ContentType.objects.get_for_model(Product)
        return Favorite.objects.filter(
            user=request.user, content_type=content_type, object_id=obj.id, is_favorited=True
        ).exists()


class ProductDetailSerializer(serializers.ModelSerializer):
    """
    Serializer for product detail API - returns complete product information
    """

    final_price = serializers.ReadOnlyField()
    has_discount = serializers.ReadOnlyField()
    image_url = serializers.SerializerMethodField()
    download_file = serializers.SerializerMethodField()
    file_format = serializers.SerializerMethodField()
    category = serializers.StringRelatedField()
    has_access = serializers.SerializerMethodField()
    is_in_basket = serializers.SerializerMethodField()
    quantity_in_basket = serializers.SerializerMethodField()
    has_bought = serializers.SerializerMethodField()
    is_favorite = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id",
            "title",
            "sub_title",
            "slug",
            "description",
            "rich_content",
            "image_url",
            "type",
            "category",
            "price",
            "final_price",
            "quantity",
            "has_discount",
            "download_file",
            "file_format",
            "has_access",
            "is_in_basket",
            "quantity_in_basket",
            "has_bought",
            "is_favorite",
        ]
        read_only_fields = [
            "final_price",
            "has_discount",
            "image_url",
            "download_file",
            "file_format",
            "has_access",
            "is_in_basket",
            "quantity_in_basket",
            "has_bought",
            "is_favorite",
        ]

    def get_image_url(self, obj):
        """Return full URL for product image"""
        if obj.image:
            request = self.context.get("request")
            if request:
                return request.build_absolute_uri(obj.image.url)
            return obj.image.url
        return None

    def get_download_file(self, obj):
        """
        Return download file URL only if user has permission to access it.
        """
        request = self.context.get("request")
        if not request:
            return None

        # Only digital products have download files
        if not obj.is_digital or not obj.download_file:
            return None

        # Get product permissions
        has_access = ProductPermissionMixin.user_has_product_access(request.user, obj)

        # Only return file URL if user has access
        if has_access:
            return request.build_absolute_uri(obj.download_file.url)

        return None

    def get_file_format(self, obj):
        """
        Return the file format/extension of the download file only if user has access.
        """
        request = self.context.get("request")
        if not request:
            return None

        # Only digital products have download files
        if not obj.is_digital or not obj.download_file:
            return None

        # Get product permissions
        has_access = ProductPermissionMixin.user_has_product_access(request.user, obj)

        # Only return file format if user has access
        if has_access:
            # Get file extension from the filename
            filename = obj.download_file.name
            _, extension = os.path.splitext(filename)
            return extension.lower().lstrip(".") if extension else None

        return None

    def get_has_access(self, obj):
        """
        Check if the current user has access to this product.
        """
        request = self.context.get("request")
        if not request:
            return False

        return ProductPermissionMixin.user_has_product_access(request.user, obj)

    def get_is_in_basket(self, obj):
        """
        Check if the product is in the user's basket.
        Works for both authenticated and anonymous users.
        """
        request = self.context.get("request")
        if not request:
            return False

        try:
            if request.user.is_authenticated:
                # For authenticated users, check their basket
                basket = Basket.objects.get(user=request.user, is_active=True)
            else:
                # For anonymous users, check session-based basket
                session_id = BasketService.get_session_id(request)
                if not session_id:
                    return False
                basket = Basket.objects.get(session_id=session_id, is_active=True)

            # Check if product exists in basket
            return basket.items.filter(product=obj).exists()
        except Basket.DoesNotExist:
            return False

    def get_quantity_in_basket(self, obj):
        """
        Get the quantity of this product in the user's basket.
        Works for both authenticated and anonymous users.
        """
        request = self.context.get("request")
        if not request:
            return 0

        try:
            if request.user.is_authenticated:
                # For authenticated users, check their basket
                basket = Basket.objects.get(user=request.user, is_active=True)
            else:
                # For anonymous users, check session-based basket
                session_id = BasketService.get_session_id(request)
                if not session_id:
                    return 0
                basket = Basket.objects.get(session_id=session_id, is_active=True)

            # Get quantity from basket item
            basket_item = basket.items.filter(product=obj).first()
            return basket_item.quantity if basket_item else 0
        except Basket.DoesNotExist:
            return 0

    def get_has_bought(self, obj):
        """
        Check if the user has bought this product before.
        Only works for authenticated users.
        """
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False

        return ProductPermissionMixin._user_has_purchased_product(request.user, obj)

    def get_is_favorite(self, obj):
        """
        Check if the current user has favorited this product.
        Returns:
        - None: if user is not authenticated
        - True: if user has favorited the product
        - False: if user hasn't favorited the product
        """
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None

        # Use the new unified Favorite model
        content_type = ContentType.objects.get_for_model(Product)
        return Favorite.objects.filter(
            user=request.user, content_type=content_type, object_id=obj.id, is_favorited=True
        ).exists()


class AddToBasketSerializer(serializers.Serializer):
    """
    Serializer for adding/subtracting products to/from basket
    """

    product_id = serializers.IntegerField(help_text=_("ID of the product to add/subtract from basket"))
    quantity = serializers.IntegerField(min_value=1, max_value=100, default=1, help_text=_("Quantity to add/subtract (1-100)"))
    action = serializers.ChoiceField(
        choices=[("add", "Add to basket"), ("subtract", "Subtract from basket")],
        default="add",
        help_text=_("Action to perform: 'add' to add items, 'subtract' to remove items"),
    )

    def validate_product_id(self, value):
        """Validate that the product exists and is available"""
        try:
            product = Product.objects.get(id=value, is_active=True)
        except Product.DoesNotExist as err:
            raise serializers.ValidationError(_("Product not found or not available.")) from err

        # Check if product is available
        if not product.is_available:
            raise serializers.ValidationError(_("Product is not available for purchase."))

        return value

    def validate(self, data):
        """Validate quantity against product stock and existing basket items"""
        product_id = data["product_id"]
        quantity = data["quantity"]
        action = data["action"]

        try:
            product = Product.objects.get(id=product_id, is_active=True)
        except Product.DoesNotExist as err:
            raise serializers.ValidationError(_("Product not found.")) from err

        # Check if user already has this product in their basket
        user = self.context["request"].user
        if user.is_authenticated:
            try:
                basket = Basket.objects.get(user=user, is_active=True)
                existing_item = basket.items.filter(product_id=product_id).first()

                # Digital product specific validations
                if product.is_digital:
                    # Check if user already owns this digital product
                    from apps.order.models import Order, OrderItem

                    user_owns_product = OrderItem.objects.filter(
                        order__user=user,
                        product=product,
                        order__status__in=[
                            Order.OrderStatus.CONFIRMED,
                            Order.OrderStatus.PROCESSING,
                            Order.OrderStatus.SHIPPED,
                            Order.OrderStatus.DELIVERED,
                        ],
                    ).exists()

                    if user_owns_product:
                        raise serializers.ValidationError(
                            _("You already own this digital product. Digital products can only be purchased once.")
                        )

                    # For digital products, limit quantity to 1
                    if action == "add" and quantity > 1:
                        raise serializers.ValidationError(_("Digital products can only be added with quantity 1."))

                if action == "subtract":
                    # Validate subtraction
                    if not existing_item:
                        raise serializers.ValidationError(_("Product is not in your basket."))

                    if existing_item.quantity < quantity:
                        raise serializers.ValidationError(
                            _("Cannot subtract {requested} items. You only have {available} in your basket.").format(
                                requested=quantity, available=existing_item.quantity
                            )
                        )
                else:
                    # Validate addition
                    if existing_item:
                        # For digital products, prevent adding if already in basket
                        if product.is_digital:
                            raise serializers.ValidationError(
                                _(
                                    "This digital product is already in your basket. Digital products can only be purchased once."
                                )
                            )

                        # Check if adding the new quantity would exceed stock
                        total_quantity = existing_item.quantity + quantity
                        if product.is_physical and product.quantity < total_quantity:
                            raise serializers.ValidationError(
                                _(
                                    "Adding this quantity would exceed available stock. You already have {existing} in your basket."
                                ).format(existing=existing_item.quantity)
                            )
                    else:
                        # For new items, check stock availability
                        if product.is_physical and product.quantity < quantity:
                            raise serializers.ValidationError(
                                _("Insufficient stock. Only {available} items available.").format(available=product.quantity)
                            )
            except Basket.DoesNotExist:
                if action == "subtract":
                    raise serializers.ValidationError(_("Product is not in your basket.")) from None
                # For addition, empty basket is fine
                pass

        return data


class CategorySerializer(serializers.ModelSerializer):
    """
    Serializer for shop categories
    """

    products_count = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = [
            "id",
            "title",
            "slug",
            "is_active",
            "products_count",
            "created_at",
        ]
        read_only_fields = ["id", "products_count", "created_at"]
        ref_name = "ShopCategory"

    def get_products_count(self, obj):
        """Return count of active products in this category"""
        return obj.products.filter(is_active=True).count()
