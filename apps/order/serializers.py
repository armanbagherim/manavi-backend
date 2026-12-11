from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from apps.base.models import City, Province, Shipping
from apps.payment.choice import SERVICE_TO_PAYMENT_METHOD

from .models import Basket, BasketItem, Discount, Order, OrderItem, ShippingInformation


class BasketItemSerializer(serializers.ModelSerializer):
    """
    Clean serializer for basket items with unified structure
    """

    id = serializers.IntegerField(read_only=True)
    title = serializers.SerializerMethodField()
    image = serializers.SerializerMethodField()
    original_price = serializers.SerializerMethodField()
    final_price = serializers.SerializerMethodField()
    total_price = serializers.SerializerMethodField()
    type = serializers.SerializerMethodField()
    slug = serializers.SerializerMethodField()
    quantity = serializers.SerializerMethodField()
    item_type = serializers.SerializerMethodField()  # digital/physical
    original_object_pk = serializers.SerializerMethodField()  # original object primary key
    created_at = serializers.DateTimeField(read_only=True)

    class Meta:
        model = BasketItem
        fields = [
            "id",
            "title",
            "image",
            "original_price",
            "final_price",
            "total_price",
            "type",
            "slug",
            "quantity",
            "item_type",
            "original_object_pk",
            "created_at",
        ]

    def get_title(self, obj):
        """Get item title"""
        if obj.product:
            return obj.product.title
        elif obj.course:
            return obj.course.title
        return None

    def get_image(self, obj):
        """Get item image URL"""
        if obj.product and obj.product.image:
            request = self.context.get("request")
            if request:
                return request.build_absolute_uri(obj.product.image.url)
            return obj.product.image.url
        elif obj.course and obj.course.image:
            request = self.context.get("request")
            if request:
                return request.build_absolute_uri(obj.course.image.url)
            return obj.course.image.url
        return None

    def get_original_price(self, obj):
        """Get original price"""
        if obj.product:
            return obj.product.price
        elif obj.course:
            return obj.course.price
        return 0

    def get_final_price(self, obj):
        """Get final price after discounts"""
        if obj.product:
            return obj.product.final_price
        elif obj.course:
            return obj.course.final_price
        return 0

    def get_total_price(self, obj):
        """Get total price for this item (final_price * quantity)"""
        if obj.product:
            return obj.product.final_price * obj.quantity
        elif obj.course:
            return obj.course.final_price * obj.quantity
        return 0

    def get_type(self, obj):
        """Get item type"""
        if obj.product:
            return "product"
        elif obj.course:
            return "course"
        return None

    def get_slug(self, obj):
        """Get item slug for navigation"""
        if obj.product:
            return obj.product.slug
        elif obj.course:
            return obj.course.slug
        return None

    def get_quantity(self, obj):
        """Get quantity - only for products, courses always return 1"""
        if obj.product:
            return obj.quantity
        elif obj.course:
            return 1
        return 0

    def get_item_type(self, obj):
        """Get whether item is digital or physical"""
        if obj.product:
            return obj.product.type  # Returns 'digital' or 'physical'
        elif obj.course:
            return "digital"  # Courses are always digital
        return None

    def get_original_object_pk(self, obj):
        """Get the primary key of the original object (product or course)"""
        if obj.product:
            return obj.product.id
        elif obj.course:
            return obj.course.id
        return None


class BasketSerializer(serializers.ModelSerializer):
    """
    Clean basket serializer with items and summary
    """

    courses = serializers.SerializerMethodField()
    products = serializers.SerializerMethodField()
    total_items = serializers.IntegerField(read_only=True)
    total_price = serializers.IntegerField(read_only=True)
    total_original_price = serializers.SerializerMethodField()
    total_discount = serializers.SerializerMethodField()
    items_count = serializers.SerializerMethodField()

    class Meta:
        model = Basket
        fields = [
            "id",
            "courses",
            "products",
            "total_items",
            "total_price",
            "total_original_price",
            "total_discount",
            "items_count",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def get_courses(self, obj):
        """Get only course items"""
        course_items = obj.items.filter(course__isnull=False)
        return BasketItemSerializer(course_items, many=True, context=self.context).data

    def get_products(self, obj):
        """Get only product items"""
        product_items = obj.items.filter(product__isnull=False)
        return BasketItemSerializer(product_items, many=True, context=self.context).data

    def get_total_original_price(self, obj):
        """Calculate total original price before discounts"""
        total = 0
        for item in obj.items.all():
            if item.product:
                total += item.product.price * item.quantity
            elif item.course:
                total += item.course.price * item.quantity
        return total

    def get_total_discount(self, obj):
        """Calculate total discount amount"""
        return self.get_total_original_price(obj) - obj.total_price

    def get_items_count(self, obj):
        """Get count of unique items (not quantities)"""
        return obj.items.count()


class BasketSummarySerializer(serializers.ModelSerializer):
    """
    Lightweight basket summary for headers/navigation
    """

    total_items = serializers.IntegerField(read_only=True)
    total_price = serializers.IntegerField(read_only=True)
    items_count = serializers.SerializerMethodField()

    class Meta:
        model = Basket
        fields = [
            "id",
            "total_items",
            "total_price",
            "items_count",
        ]
        read_only_fields = ["id"]

    def get_items_count(self, obj):
        """Get count of unique items"""
        return obj.items.count()


class OrderPreviewSerializer(serializers.Serializer):
    """
    Serializer for order preview with discount, payment method, and shipping
    """

    discount_code = serializers.CharField(
        max_length=50, required=False, allow_blank=True, help_text=_("Optional discount code to apply")
    )
    payment_method = serializers.ChoiceField(
        choices=[(v, k) for k, v in SERVICE_TO_PAYMENT_METHOD.items()],
        default="zarinpal",
        help_text=_("Payment method for the order"),
    )
    shipping = serializers.PrimaryKeyRelatedField(
        queryset=Shipping.objects.filter(is_active=True),
        required=False,
        allow_null=True,
        help_text=_("Shipping method (required for physical items)"),
    )

    def validate(self, attrs):
        """Validate discount code, payment method, and shipping if provided"""
        discount_code = attrs.get("discount_code")
        payment_method = attrs.get("payment_method")
        shipping = attrs.get("shipping")

        # Validate discount code if provided
        if discount_code:
            # Remove spaces only (keep case sensitivity)
            discount_code = discount_code.strip()

            # Check if code contains only alphanumeric characters and hyphens
            if not discount_code.replace("-", "").isalnum():
                raise serializers.ValidationError(
                    {"discount_code": _("Discount code can only contain letters, numbers, and hyphens.")}
                )

            # Validate discount code exists and is active
            user = self.context["request"].user
            try:
                discount = Discount.objects.get(discount_code=discount_code, is_active=True)

                # Check if discount is user-specific and matches current user
                if discount.user and discount.user != user:
                    raise serializers.ValidationError(
                        {"discount_code": _("This discount code is not valid for your account.")}
                    )

                # Check if discount quantity is available
                if discount.quantity <= 0:
                    raise serializers.ValidationError({"discount_code": _("This discount code has expired.")})

                attrs["discount"] = discount

            except Discount.DoesNotExist:
                raise serializers.ValidationError({"discount_code": _("Invalid or expired discount code.")}) from None

        # Validate payment method
        if payment_method and payment_method not in SERVICE_TO_PAYMENT_METHOD.values():
            raise serializers.ValidationError({"payment_method": _("Invalid payment method selected.")})

        # Validate shipping method
        if shipping and not shipping.is_active:
            raise serializers.ValidationError({"shipping": _("Selected shipping method is not available.")})

        # Check if shipping is required but not provided
        # Note: We'll check this in the view after getting the basket to see if it has physical items
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            try:
                basket = Basket.objects.get(user=request.user, is_active=True)
                if not basket.is_all_digital and not shipping:
                    raise serializers.ValidationError({"shipping": _("Shipping method is required for physical items.")})
            except Basket.DoesNotExist:
                # Basket doesn't exist, validation will be handled in the view
                pass

        return attrs


class OrderItemSerializer(serializers.ModelSerializer):
    """
    Serializer for order items
    """

    title = serializers.SerializerMethodField()
    type = serializers.SerializerMethodField()
    slug = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = ["id", "title", "type", "slug", "price", "total_price", "quantity", "created_at"]
        read_only_fields = ["id", "created_at"]

    def get_title(self, obj):
        """Get item title"""
        if obj.product:
            return obj.product.title
        elif obj.course:
            return obj.course.title
        return None

    def get_type(self, obj):
        """Get item type"""
        if obj.product:
            return "product"
        elif obj.course:
            return "course"
        return None

    def get_slug(self, obj):
        """Get item slug for navigation"""
        if obj.product:
            return obj.product.slug
        elif obj.course:
            return obj.course.slug
        return None


class OrderSerializer(serializers.ModelSerializer):
    """
    Serializer for orders
    """

    items = OrderItemSerializer(many=True, read_only=True)
    discount_code = serializers.CharField(source="discount.discount_code", read_only=True)
    discount_amount = serializers.IntegerField(read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    items_count = serializers.IntegerField(read_only=True)
    shipping_info = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            "id",
            "price",
            "total_price",
            "discount_code",
            "discount_amount",
            "status",
            "status_display",
            "tracking_number",
            "notes",
            "payment_method",
            "shipping_info",
            "items",
            "items_count",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "price",
            "total_price",
            "discount_amount",
            "status",
            "tracking_number",
            "items",
            "items_count",
            "created_at",
        ]

    def get_shipping_info(self, obj):
        """Get shipping information"""
        if obj.shipping:
            return {
                "id": obj.shipping.id,
                "title": obj.shipping.title,
                "sub_title": obj.shipping.sub_title,
                "price": obj.shipping.price,
            }
        return None


class OrderCreateSerializer(serializers.Serializer):
    """
    Serializer for creating orders from basket

    **Profile and Address Auto-Population:**
    When creating an order with physical items, if the user provides complete shipping information
    but has incomplete profile or address information, the system will automatically populate their
    profile and address from the shipping information they provided.

    **Required for Physical Items:**
    - Shipping method
    - Complete shipping information (all fields must be provided)

    **Required for All Orders:**
    - Active basket with items
    - Valid discount code (if provided)
    """

    discount_code = serializers.CharField(
        max_length=50, required=False, allow_blank=True, help_text=_("Optional discount code to apply")
    )
    notes = serializers.CharField(
        max_length=500, required=False, allow_blank=True, help_text=_("Optional notes for the order")
    )
    payment_method = serializers.ChoiceField(
        choices=[(v, k) for k, v in SERVICE_TO_PAYMENT_METHOD.items()],
        default="zarinpal",
        help_text=_("Payment method for the order"),
    )
    shipping = serializers.PrimaryKeyRelatedField(
        queryset=Shipping.objects.filter(is_active=True),
        required=False,
        allow_null=True,
        help_text=_("Shipping method (optional)"),
    )

    # Shipping Information fields
    shipping_full_name = serializers.CharField(max_length=255, required=False, help_text=_("Full name for shipping"))
    shipping_phone_number = serializers.CharField(max_length=20, required=False, help_text=_("Phone number for shipping"))
    shipping_email = serializers.CharField(
        max_length=255, required=False, allow_blank=True, help_text=_("Email for shipping (optional)")
    )
    shipping_city = serializers.PrimaryKeyRelatedField(
        queryset=City.objects.all(), required=False, help_text=_("City for shipping")
    )
    shipping_province = serializers.PrimaryKeyRelatedField(
        queryset=Province.objects.all(), required=False, help_text=_("Province for shipping")
    )
    shipping_address_text = serializers.CharField(required=False, help_text=_("Address text for shipping"))
    shipping_postal_code = serializers.CharField(max_length=10, required=False, help_text=_("Postal code for shipping"))

    def validate(self, attrs):
        """Validate discount code if provided and check basket has items"""
        discount_code = attrs.get("discount_code")
        user = self.context["request"].user

        # Check if user has items in basket
        try:
            basket = Basket.objects.get(user=user, is_active=True)
            if not basket.items.exists():
                raise serializers.ValidationError(_("Your basket is empty. Please add items before creating an order."))
        except Basket.DoesNotExist:
            raise serializers.ValidationError(_("No active basket found. Please add items to your basket first.")) from None

        # Check shipping requirements for physical items
        if not basket.is_all_digital:
            # Physical items require shipping method
            shipping = attrs.get("shipping")
            if not shipping:
                raise serializers.ValidationError({"shipping": _("Shipping method is required for physical items.")})

            # Check if shipping information is complete
            shipping_fields = [
                "shipping_full_name",
                "shipping_phone_number",
                "shipping_city",
                "shipping_province",
                "shipping_address_text",
                "shipping_postal_code",
            ]

            # Check which fields are missing
            missing_fields = [field for field in shipping_fields if not attrs.get(field)]

            # If shipping information is complete, check if we should update user profile and address
            if not missing_fields:
                # User provided complete shipping information
                # Check if user profile or address is incomplete
                if not user.has_complete_shipping_info:
                    # Store shipping info to update user profile and address after order creation
                    attrs["_update_user_profile"] = True
                    attrs["_shipping_info_for_profile"] = {
                        "full_name": attrs.get("shipping_full_name"),
                        "phone_number": attrs.get("shipping_phone_number"),
                        "email": attrs.get("shipping_email"),
                        "city": attrs.get("shipping_city"),
                        "province": attrs.get("shipping_province"),
                        "address_text": attrs.get("shipping_address_text"),
                        "postal_code": attrs.get("shipping_postal_code"),
                    }
            else:
                # Some shipping information is missing, require all shipping fields
                raise serializers.ValidationError(
                    {
                        "shipping_info": _("Shipping information is required for physical items. Missing: {}").format(
                            ", ".join(missing_fields)
                        )
                    }
                )

            # Validate city and province relationship
            shipping_city = attrs.get("shipping_city")
            shipping_province = attrs.get("shipping_province")

            # Check if one is provided without the other
            if shipping_city and not shipping_province:
                raise serializers.ValidationError({"shipping_province": _("Province is required when city is provided.")})
            elif shipping_province and not shipping_city:
                raise serializers.ValidationError({"shipping_city": _("City is required when province is provided.")})
            # Check if both are provided but city doesn't belong to province
            elif shipping_city and shipping_province and shipping_city.province != shipping_province:
                raise serializers.ValidationError(
                    {"shipping_city": _("Selected city does not belong to the selected province.")}
                )

        # Check product quantities
        for basket_item in basket.items.all():
            if basket_item.product and basket_item.product.is_physical and basket_item.product.quantity < basket_item.quantity:
                raise serializers.ValidationError(
                    _("Insufficient stock for product '{}'. Available: {}, Requested: {}").format(
                        basket_item.product.title, basket_item.product.quantity, basket_item.quantity
                    )
                )

        # Validate discount code if provided
        if discount_code:
            # Remove spaces only (keep case sensitivity)
            discount_code = discount_code.strip()

            # Check if code contains only alphanumeric characters and hyphens
            if not discount_code.replace("-", "").isalnum():
                raise serializers.ValidationError(
                    {"discount_code": _("Discount code can only contain letters, numbers, and hyphens.")}
                )

            # Validate discount code exists and is active
            try:
                discount = Discount.objects.get(discount_code=discount_code, is_active=True)

                # Check if discount is user-specific and matches current user
                if discount.user and discount.user != user:
                    raise serializers.ValidationError(
                        {"discount_code": _("This discount code is not valid for your account.")}
                    )

                # Check if discount quantity is available
                if discount.quantity <= 0:
                    raise serializers.ValidationError({"discount_code": _("This discount code has expired.")})

                attrs["discount"] = discount

            except Discount.DoesNotExist:
                raise serializers.ValidationError({"discount_code": _("Invalid or expired discount code.")}) from None

        return attrs
