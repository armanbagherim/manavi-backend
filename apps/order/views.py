from django.db import transaction
from django.utils.translation import gettext_lazy as _
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from apps.base.models import Shipping
from apps.payment import choice
from apps.payment.choice import SERVICE_TO_PAYMENT_METHOD
from apps.payment.models import Gateway, OrderPaymentRequest, Transaction
from apps.payment.payment_services import BasePayService

from .mixins import AuthenticatedOrSessionPermission, SessionBasketMixin
from .models import Basket, BasketItem, Discount, Order, OrderItem, ShippingInformation
from .serializers import (
    BasketItemSerializer,
    BasketSerializer,
    BasketSummarySerializer,
    OrderCreateSerializer,
    OrderPreviewSerializer,
    OrderSerializer,
)


class BasketView(generics.RetrieveAPIView, SessionBasketMixin):
    """
    API endpoint for viewing user's complete basket with all items and details.
    Supports both authenticated and anonymous users.
    """

    serializer_class = BasketSerializer
    permission_classes = [AuthenticatedOrSessionPermission]

    @swagger_auto_schema(
        responses={
            200: openapi.Response(
                description="Complete basket with all items and summary",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "id": openapi.Schema(type=openapi.TYPE_INTEGER, description="Basket ID"),
                        "courses": openapi.Schema(
                            type=openapi.TYPE_ARRAY,
                            items=openapi.Schema(type=openapi.TYPE_OBJECT),
                            description="List of course items in basket",
                        ),
                        "products": openapi.Schema(
                            type=openapi.TYPE_ARRAY,
                            items=openapi.Schema(type=openapi.TYPE_OBJECT),
                            description="List of product items in basket",
                        ),
                        "total_items": openapi.Schema(type=openapi.TYPE_INTEGER, description="Total quantity of all items"),
                        "total_price": openapi.Schema(type=openapi.TYPE_INTEGER, description="Total price after discounts"),
                        "total_original_price": openapi.Schema(
                            type=openapi.TYPE_INTEGER, description="Total original price before discounts"
                        ),
                        "total_discount": openapi.Schema(type=openapi.TYPE_INTEGER, description="Total discount amount"),
                        "items_count": openapi.Schema(type=openapi.TYPE_INTEGER, description="Number of unique items"),
                        "created_at": openapi.Schema(
                            type=openapi.TYPE_STRING, format=openapi.FORMAT_DATETIME, description="Basket creation date"
                        ),
                    },
                ),
            ),
        },
        tags=["Order"],
        operation_description="""
        Get the current user's or session's complete basket with all items, prices, and summary information.

        **Access Requirements:**
        - User must be authenticated, OR
        - Request must include x-session-id header

        **Supports both authenticated and anonymous users:**
        - Authenticated users: Uses user account
        - Anonymous users: Uses session-based identification (requires x-session-id header)

        **Response includes:**
        - Separate lists for courses and products
        - Individual item details (title, image, prices, quantity)
        - Basket totals and summary
        - Discount calculations
        - Item counts

        **Use this endpoint for:**
        - Basket page display
        - Complete basket overview
        - Detailed item information
        """,
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_object(self):
        """
        Get or create user's or session's active basket.
        """
        return self.get_or_create_basket(self.request)

    def get_queryset(self):
        """
        Optimize basket query with related items.
        """
        # Check if this is a schema generation request
        if getattr(self, "swagger_fake_view", False):
            return Basket.objects.none()

        return self.get_basket_queryset(self.request)


class BasketSummaryView(generics.RetrieveAPIView, SessionBasketMixin):
    """
    API endpoint for lightweight basket summary (for headers/navigation).
    Supports both authenticated and anonymous users.
    """

    serializer_class = BasketSummarySerializer
    permission_classes = [AuthenticatedOrSessionPermission]

    @swagger_auto_schema(
        responses={
            200: openapi.Response(
                description="Lightweight basket summary",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "id": openapi.Schema(type=openapi.TYPE_INTEGER, description="Basket ID"),
                        "total_items": openapi.Schema(type=openapi.TYPE_INTEGER, description="Total quantity of all items"),
                        "total_price": openapi.Schema(type=openapi.TYPE_INTEGER, description="Total price after discounts"),
                        "items_count": openapi.Schema(type=openapi.TYPE_INTEGER, description="Number of unique items"),
                    },
                ),
            ),
        },
        tags=["Order"],
        operation_description="""
        Get lightweight basket summary for navigation headers and quick overview.

        **Access Requirements:**
        - User must be authenticated, OR
        - Request must include x-session-id header

        **Supports both authenticated and anonymous users:**
        - Authenticated users: Uses user account
        - Anonymous users: Uses session-based identification (requires x-session-id header)

        **Response includes:**
        - Total items count
        - Total price
        - Number of unique items

        **Use this endpoint for:**
        - Header/navigation basket display
        - Quick basket status
        - Frequent updates (lightweight)
        """,
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_object(self):
        """
        Get or create user's or session's active basket.
        """
        return self.get_or_create_basket(self.request)

    def get_queryset(self):
        """
        Optimize basket query for summary.
        """
        # Check if this is a schema generation request
        if getattr(self, "swagger_fake_view", False):
            return Basket.objects.none()

        return self.get_basket_queryset(self.request)


class BasketItemsView(generics.ListAPIView, SessionBasketMixin):
    """
    API endpoint for viewing only basket items (without basket metadata).
    Supports both authenticated and anonymous users.
    """

    serializer_class = BasketItemSerializer
    permission_classes = [AuthenticatedOrSessionPermission]

    @swagger_auto_schema(
        responses={
            200: openapi.Response(
                description="List of basket items",
                schema=openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            "id": openapi.Schema(type=openapi.TYPE_INTEGER, description="Item ID"),
                            "title": openapi.Schema(type=openapi.TYPE_STRING, description="Item title"),
                            "image": openapi.Schema(type=openapi.TYPE_STRING, description="Item image URL"),
                            "original_price": openapi.Schema(type=openapi.TYPE_INTEGER, description="Original price"),
                            "final_price": openapi.Schema(
                                type=openapi.TYPE_INTEGER, description="Final price after discounts"
                            ),
                            "total_price": openapi.Schema(type=openapi.TYPE_INTEGER, description="Total price for this item"),
                            "type": openapi.Schema(
                                type=openapi.TYPE_STRING, enum=["product", "course"], description="Item type"
                            ),
                            "slug": openapi.Schema(type=openapi.TYPE_STRING, description="Item slug for navigation"),
                            "quantity": openapi.Schema(type=openapi.TYPE_INTEGER, description="Item quantity"),
                            "created_at": openapi.Schema(
                                type=openapi.TYPE_STRING, format=openapi.FORMAT_DATETIME, description="Item creation date"
                            ),
                        },
                    ),
                    description="List of basket items ordered by creation date (newest first)",
                ),
            ),
        },
        tags=["Order"],
        operation_description="""
        Get only the items in the user's or session's basket without basket metadata.

        **Access Requirements:**
        - User must be authenticated, OR
        - Request must include x-session-id header

        **Supports both authenticated and anonymous users:**
        - Authenticated users: Uses user account
        - Anonymous users: Uses session-based identification (requires x-session-id header)

        **Response includes:**
        - Individual item details
        - Item prices and quantities
        - Item types (product/course)
        - Navigation slugs

        **Use this endpoint for:**
        - Item-specific operations
        - Item list display
        - Individual item management
        """,
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        """
        Return items from user's or session's active basket with optimized queries.
        """
        # Check if this is a schema generation request
        if getattr(self, "swagger_fake_view", False):
            return BasketItem.objects.none()

        try:
            basket = self.get_or_create_basket(self.request)
            return basket.items.all().select_related("product", "course").order_by("-created_at")
        except Basket.DoesNotExist:
            return BasketItem.objects.none()


class OrderPreviewView(generics.CreateAPIView):
    """
    API endpoint for previewing order with discount, payment method, and shipping
    """

    serializer_class = OrderPreviewSerializer
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        request_body=OrderPreviewSerializer,
        responses={
            200: openapi.Response(
                description="Order preview with calculated totals including shipping",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "basket_summary": openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                "total_items": openapi.Schema(
                                    type=openapi.TYPE_INTEGER, description="Total quantity of items"
                                ),
                                "total_original_price": openapi.Schema(
                                    type=openapi.TYPE_INTEGER, description="Original price before discount"
                                ),
                                "items_count": openapi.Schema(type=openapi.TYPE_INTEGER, description="Number of unique items"),
                                "has_physical_items": openapi.Schema(
                                    type=openapi.TYPE_BOOLEAN, description="Whether basket contains physical items"
                                ),
                            },
                        ),
                        "discount_info": openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                "discount_code": openapi.Schema(type=openapi.TYPE_STRING, description="Applied discount code"),
                                "discount_type": openapi.Schema(
                                    type=openapi.TYPE_STRING, description="Discount type (percent/value)"
                                ),
                                "discount_value": openapi.Schema(type=openapi.TYPE_INTEGER, description="Discount value"),
                                "discount_amount": openapi.Schema(
                                    type=openapi.TYPE_INTEGER, description="Calculated discount amount"
                                ),
                            },
                        ),
                        "payment_info": openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                "payment_method": openapi.Schema(
                                    type=openapi.TYPE_STRING, description="Selected payment method"
                                ),
                                "payment_method_display": openapi.Schema(
                                    type=openapi.TYPE_STRING, description="Payment method display name"
                                ),
                            },
                        ),
                        "shipping_info": openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                "shipping_id": openapi.Schema(
                                    type=openapi.TYPE_INTEGER, description="Selected shipping method ID"
                                ),
                                "shipping_title": openapi.Schema(
                                    type=openapi.TYPE_STRING, description="Shipping method title"
                                ),
                                "shipping_sub_title": openapi.Schema(
                                    type=openapi.TYPE_STRING, description="Shipping method sub title"
                                ),
                                "shipping_price": openapi.Schema(type=openapi.TYPE_INTEGER, description="Shipping cost"),
                                "is_required": openapi.Schema(
                                    type=openapi.TYPE_BOOLEAN, description="Whether shipping is required"
                                ),
                            },
                        ),
                        "price_breakdown": openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                "subtotal": openapi.Schema(type=openapi.TYPE_INTEGER, description="Price before discount"),
                                "discount_amount": openapi.Schema(type=openapi.TYPE_INTEGER, description="Discount amount"),
                                "subtotal_after_discount": openapi.Schema(
                                    type=openapi.TYPE_INTEGER, description="Price after discount"
                                ),
                                "shipping_cost": openapi.Schema(type=openapi.TYPE_INTEGER, description="Shipping cost"),
                                "total_price": openapi.Schema(type=openapi.TYPE_INTEGER, description="Final total price"),
                            },
                        ),
                    },
                ),
            ),
            400: openapi.Response(
                description="Invalid request data",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "discount_code": openapi.Schema(
                            type=openapi.TYPE_ARRAY, items=openapi.Schema(type=openapi.TYPE_STRING)
                        ),
                        "payment_method": openapi.Schema(
                            type=openapi.TYPE_ARRAY, items=openapi.Schema(type=openapi.TYPE_STRING)
                        ),
                        "shipping": openapi.Schema(type=openapi.TYPE_ARRAY, items=openapi.Schema(type=openapi.TYPE_STRING)),
                        "error": openapi.Schema(type=openapi.TYPE_STRING),
                    },
                ),
            ),
        },
        tags=["Order"],
        operation_description="""
        Preview order with applied discount, payment method, and shipping validation.

        **Validates and calculates:**
        - Discount code validation (format, existence, user restrictions, quantity)
        - Payment method validation
        - Shipping method validation and cost calculation
        - Basket totals and item counts
        - Comprehensive price breakdown with shipping
        - Address information for delivery (automatic for physical items)

        **Use this endpoint for:**
        - Order confirmation page
        - Real-time discount validation
        - Shipping cost estimation
        - Payment method validation
        - Final price calculation with all costs
        - Address verification
        """,
    )
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            with transaction.atomic():
                user = request.user

                # Get user's basket
                try:
                    basket = Basket.objects.get(user=user, is_active=True)
                except Basket.DoesNotExist:
                    return Response(
                        {"error": _("No active basket found. Please add items to your basket first.")},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                # Calculate basket totals
                total_original_price = 0
                total_items = 0
                items_count = basket.items.count()

                for item in basket.items.all():
                    if item.product:
                        total_original_price += item.product.final_price * item.quantity
                    elif item.course:
                        total_original_price += item.course.final_price * item.quantity
                    total_items += item.quantity

                # Calculate discount
                discount_amount = 0
                discount_info = None
                if "discount" in serializer.validated_data:
                    discount = serializer.validated_data["discount"]
                    if discount.type == Discount.DiscountType.PERCENT:
                        discount_amount = int(total_original_price * discount.value / 100)
                    else:
                        discount_amount = min(discount.value, total_original_price)

                    discount_info = {
                        "discount_code": discount.discount_code,
                        "discount_type": discount.type,
                        "discount_value": discount.value,
                        "discount_amount": discount_amount,
                    }

                # Get payment method info
                payment_method = serializer.validated_data.get("payment_method", "zarinpal")
                payment_info = {
                    "payment_method": payment_method,
                    "payment_method_display": dict(SERVICE_TO_PAYMENT_METHOD.items()).get(payment_method, payment_method),
                }

                # Get shipping info
                shipping = serializer.validated_data.get("shipping")
                shipping_info = None
                shipping_cost = 0

                if shipping:
                    # Only apply shipping cost if basket contains physical items
                    if not basket.is_all_digital:
                        shipping_cost = shipping.price

                    shipping_info = {
                        "shipping_id": shipping.id,
                        "shipping_title": shipping.title,
                        "shipping_sub_title": shipping.sub_title,
                        "shipping_price": shipping_cost,  # Use calculated shipping_cost instead of shipping.price
                        "is_required": not basket.is_all_digital,
                    }
                elif not basket.is_all_digital:
                    # Physical items but no shipping selected
                    shipping_info = {
                        "shipping_id": None,
                        "shipping_title": None,
                        "shipping_sub_title": None,
                        "shipping_price": 0,
                        "is_required": True,
                    }

                # Calculate price breakdown
                subtotal_after_discount = total_original_price - discount_amount
                total_price = subtotal_after_discount + shipping_cost

                price_breakdown = {
                    "subtotal": total_original_price,
                    "discount_amount": discount_amount,
                    "subtotal_after_discount": subtotal_after_discount,
                    "shipping_cost": shipping_cost,
                    "total_price": total_price,
                }

                return Response(
                    {
                        "basket_summary": {
                            "total_items": total_items,
                            "total_original_price": total_original_price,
                            "items_count": items_count,
                            "has_physical_items": not basket.is_all_digital,
                        },
                        "discount_info": discount_info,
                        "payment_info": payment_info,
                        "shipping_info": shipping_info,
                        "price_breakdown": price_breakdown,
                    }
                )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class OrderCreateView(generics.CreateAPIView):
    """
    API endpoint for creating orders from basket and initiating payment
    """

    serializer_class = OrderCreateSerializer
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        request_body=OrderCreateSerializer,
        responses={
            201: openapi.Response(
                description="Order created successfully and payment initiated",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "order": openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                "id": openapi.Schema(type=openapi.TYPE_INTEGER, description="Order ID"),
                                "price": openapi.Schema(type=openapi.TYPE_INTEGER, description="Original price"),
                                "total_price": openapi.Schema(
                                    type=openapi.TYPE_INTEGER, description="Final price after discount"
                                ),
                                "status": openapi.Schema(type=openapi.TYPE_INTEGER, description="Order status"),
                                "created_at": openapi.Schema(
                                    type=openapi.TYPE_STRING, format=openapi.FORMAT_DATETIME, description="Order creation date"
                                ),
                            },
                        ),
                        "payment": openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                "msg": openapi.Schema(type=openapi.TYPE_STRING, description="Payment response message"),
                                "status": openapi.Schema(type=openapi.TYPE_INTEGER, description="Payment status code"),
                                "transaction": openapi.Schema(type=openapi.TYPE_OBJECT, description="Transaction details"),
                                "terminal_url": openapi.Schema(type=openapi.TYPE_STRING, description="Payment gateway URL"),
                                "terminal_params": openapi.Schema(type=openapi.TYPE_OBJECT, description="Payment parameters"),
                                "terminal_method": openapi.Schema(
                                    type=openapi.TYPE_STRING, description="HTTP method for payment"
                                ),
                            },
                        ),
                    },
                ),
            ),
            400: openapi.Response(
                description="Invalid request data or basket issues",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "discount_code": openapi.Schema(
                            type=openapi.TYPE_ARRAY, items=openapi.Schema(type=openapi.TYPE_STRING)
                        ),
                        "error": openapi.Schema(type=openapi.TYPE_STRING),
                    },
                ),
            ),
        },
        tags=["Order"],
        operation_description="""
        Create a new order from the user's basket and initiate payment.

        **Process:**
        1. Validates basket has items
        2. Applies discount code if provided
        3. Requires shipping method and complete shipping information for physical items
        4. Auto-populates user profile and address from shipping information if user profile/address is incomplete
        5. Creates order and order items
        6. Deactivates basket after successful order creation
        7. Initiates payment and returns terminal URL

        **Profile and Address Auto-Population:**
        If the user provides complete shipping information but has incomplete profile or address 
        information, the system will automatically populate their profile and address from the 
        shipping information they provided.

        **Response includes:**
        - Order details (ID, prices, status)
        - Payment information (terminal URL, transaction details)

        **Use this endpoint for:**
        - Complete checkout process
        - Order creation with immediate payment initiation
        - Converting basket to order with payment
        """,
    )
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            user = request.user

            try:
                with transaction.atomic():
                    # Get user's basket
                    basket = Basket.objects.select_for_update().get(user=user, is_active=True)

                    if not basket.items.exists():
                        return Response(
                            {"error": _("Your basket is empty. Please add items before creating an order.")},
                            status=status.HTTP_400_BAD_REQUEST,
                        )

                    # Calculate totals
                    original_price = 0
                    for item in basket.items.all():
                        if item.product:
                            original_price += item.product.final_price * item.quantity
                        elif item.course:
                            original_price += item.course.final_price * item.quantity

                    # Apply discount if provided
                    discount = None
                    discount_amount = 0
                    price_after_discount = original_price  # Initialize price after discount

                    if "discount" in serializer.validated_data:
                        discount = serializer.validated_data["discount"]
                        if discount.type == Discount.DiscountType.PERCENT:
                            discount_amount = int(original_price * discount.value / 100)
                        else:
                            discount_amount = min(discount.value, original_price)

                        # Decrease discount quantity
                        discount.quantity -= 1
                        discount.save()

                        price_after_discount = original_price - discount_amount

                    # Get shipping method
                    shipping = serializer.validated_data.get("shipping")
                    # Only apply shipping cost if basket contains physical items
                    shipping_cost = shipping.price if shipping and not basket.is_all_digital else 0

                    # Calculate final total price (after discount + shipping)
                    final_total_price = price_after_discount + shipping_cost

                    # Create order
                    order = Order.objects.create(
                        user=user,
                        shipping=shipping,
                        price=original_price,
                        discount=discount,
                        total_price=final_total_price,
                        notes=serializer.validated_data.get("notes", ""),
                        payment_method=serializer.validated_data.get("payment_method", "zarinpal"),
                    )

                    # Create shipping information for physical items
                    # Note: User profile and address may be auto-populated from shipping information
                    # when user profile/address is incomplete
                    if not basket.is_all_digital:
                        ShippingInformation.objects.create(
                            order=order,
                            full_name=serializer.validated_data.get("shipping_full_name"),
                            phone_number=serializer.validated_data.get("shipping_phone_number"),
                            email=serializer.validated_data.get("shipping_email"),
                            city=serializer.validated_data.get("shipping_city"),
                            province=serializer.validated_data.get("shipping_province"),
                            address_text=serializer.validated_data.get("shipping_address_text"),
                            postal_code=serializer.validated_data.get("shipping_postal_code"),
                        )

                    # Update user profile and address from shipping information if needed
                    if serializer.validated_data.get("_update_user_profile"):
                        shipping_info = serializer.validated_data.get("_shipping_info_for_profile")

                        # Update user profile if fields are missing
                        if not user.full_name and shipping_info.get("full_name"):
                            user.full_name = shipping_info["full_name"]
                        if not user.email and shipping_info.get("email"):
                            user.email = shipping_info["email"]

                        # Update or create active address if address fields are missing
                        active_address = user.active_address
                        if not active_address:
                            # Create new active address
                            from apps.account.models import Address

                            active_address = Address.objects.create(
                                user=user,
                                receiver_name=shipping_info.get("full_name"),
                                phone_number=shipping_info.get("phone_number"),
                                province=shipping_info.get("province"),
                                city=shipping_info.get("city"),
                                postal_code=shipping_info.get("postal_code"),
                                address_text=shipping_info.get("address_text"),
                                is_active=True,
                            )
                        else:
                            # Update existing active address if fields are missing
                            if not active_address.city and shipping_info.get("city"):
                                active_address.city = shipping_info["city"]
                            if not active_address.province and shipping_info.get("province"):
                                active_address.province = shipping_info["province"]
                            if not active_address.address_text and shipping_info.get("address_text"):
                                active_address.address_text = shipping_info["address_text"]
                            if not active_address.postal_code and shipping_info.get("postal_code"):
                                active_address.postal_code = shipping_info["postal_code"]
                            if not active_address.receiver_name and shipping_info.get("full_name"):
                                active_address.receiver_name = shipping_info["full_name"]
                            active_address.save()

                        user.save()

                    # Create order items
                    for basket_item in basket.items.all():
                        if basket_item.product:
                            OrderItem.objects.create(
                                order=order,
                                product=basket_item.product,
                                price=basket_item.product.final_price,
                                total_price=basket_item.product.final_price * basket_item.quantity,
                                type_item=OrderItem.ItemType.PRODUCT,
                                quantity=basket_item.quantity,
                            )
                        elif basket_item.course:
                            OrderItem.objects.create(
                                order=order,
                                course=basket_item.course,
                                price=basket_item.course.final_price,
                                total_price=basket_item.course.final_price * basket_item.quantity,
                                type_item=OrderItem.ItemType.COURSE,
                                quantity=basket_item.quantity,
                            )

                    # Note: Basket deactivation is handled by Django lifecycle hook
                    # when order status changes from PENDING to any other status

                    # Return created order
                    order_serializer = OrderSerializer(order, context={"request": request})
                    response_data = {
                        "order": order_serializer.data,
                    }

                    # Get the gateway for the payment method
                    try:
                        gateway = Gateway.objects.get(service=order.payment_method)
                    except Gateway.DoesNotExist:
                        return Response(
                            {"error": _("Payment gateway not found for the selected payment method.")},
                            status=status.HTTP_400_BAD_REQUEST,
                        )

                    # Create payment request
                    order_payment_request = OrderPaymentRequest.objects.create(
                        order=order,
                        user=user,
                        user_selected_gateway=gateway,
                    )

                    # Process payment request (handles both automatic success and normal payment)
                    try:
                        pay_request_response = order_payment_request.pay_request(request)
                        response_data["payment"] = pay_request_response.to_dict()
                    except Exception as e:
                        return Response(
                            {"error": _("An error occurred while processing payment. Please try again.")},
                            status=status.HTTP_400_BAD_REQUEST,
                        )

                    return Response(response_data, status=status.HTTP_201_CREATED)

            except Basket.DoesNotExist:
                return Response(
                    {"error": _("No active basket found. Please add items to your basket first.")},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            except Exception as e:
                return Response(
                    {"error": _("An error occurred while creating the order. Please try again.")},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class OrderListView(generics.ListAPIView):
    """
    API endpoint for listing user's orders
    """

    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        responses={
            200: openapi.Response(
                description="List of user's orders",
                schema=openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            "id": openapi.Schema(type=openapi.TYPE_INTEGER, description="Order ID"),
                            "price": openapi.Schema(type=openapi.TYPE_INTEGER, description="Original price"),
                            "total_price": openapi.Schema(type=openapi.TYPE_INTEGER, description="Final price"),
                            "status": openapi.Schema(type=openapi.TYPE_INTEGER, description="Order status"),
                            "created_at": openapi.Schema(
                                type=openapi.TYPE_STRING, format=openapi.FORMAT_DATETIME, description="Order creation date"
                            ),
                        },
                    ),
                    description="User's orders ordered by creation date (newest first)",
                ),
            ),
        },
        tags=["Order"],
        operation_description="""
        Get list of user's orders with details.

        **Response includes:**
        - Order details (ID, prices, status)
        - Discount information
        - Address information
        - Order items
        - Payment method

        **Use this endpoint for:**
        - Order history page
        - Order tracking
        - Order management
        """,
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        """Return user's orders with optimized queries"""
        # Check if this is a schema generation request
        if getattr(self, "swagger_fake_view", False):
            return Order.objects.none()

        user = self.request.user
        return (
            Order.objects.filter(user=user)
            .select_related("discount", "address")
            .prefetch_related("items__product", "items__course")
            .order_by("-created_at")
        )


class OrderDetailView(generics.RetrieveAPIView):
    """
    API endpoint for viewing order details
    """

    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        responses={
            200: openapi.Response(
                description="Order details",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "id": openapi.Schema(type=openapi.TYPE_INTEGER, description="Order ID"),
                        "price": openapi.Schema(type=openapi.TYPE_INTEGER, description="Original price"),
                        "total_price": openapi.Schema(type=openapi.TYPE_INTEGER, description="Final price"),
                        "discount_code": openapi.Schema(type=openapi.TYPE_STRING, description="Applied discount code"),
                        "discount_amount": openapi.Schema(type=openapi.TYPE_INTEGER, description="Discount amount"),
                        "status": openapi.Schema(type=openapi.TYPE_INTEGER, description="Order status"),
                        "status_display": openapi.Schema(type=openapi.TYPE_STRING, description="Order status display name"),
                        "items": openapi.Schema(
                            type=openapi.TYPE_ARRAY,
                            items=openapi.Schema(
                                type=openapi.TYPE_OBJECT,
                                properties={
                                    "id": openapi.Schema(type=openapi.TYPE_INTEGER, description="Item ID"),
                                    "title": openapi.Schema(type=openapi.TYPE_STRING, description="Item title"),
                                    "type": openapi.Schema(type=openapi.TYPE_STRING, description="Item type"),
                                    "price": openapi.Schema(type=openapi.TYPE_INTEGER, description="Item price"),
                                    "quantity": openapi.Schema(type=openapi.TYPE_INTEGER, description="Item quantity"),
                                },
                            ),
                            description="Order items",
                        ),
                        "created_at": openapi.Schema(
                            type=openapi.TYPE_STRING, format=openapi.FORMAT_DATETIME, description="Order creation date"
                        ),
                    },
                ),
            ),
            404: openapi.Response(
                description="Order not found",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "detail": openapi.Schema(type=openapi.TYPE_STRING),
                    },
                ),
            ),
        },
        tags=["Order"],
        operation_description="""
        Get detailed information about a specific order.

        **Response includes:**
        - Complete order details
        - All order items with prices
        - Discount and address information
        - Order status and tracking

        **Use this endpoint for:**
        - Order detail page
        - Order tracking
        - Order confirmation
        """,
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        """Return user's orders with optimized queries"""
        # Check if this is a schema generation request
        if getattr(self, "swagger_fake_view", False):
            return Order.objects.none()

        user = self.request.user
        return (
            Order.objects.filter(user=user)
            .select_related("discount", "address")
            .prefetch_related("items__product", "items__course")
        )


class PaymentMethodsView(generics.ListAPIView):
    """
    API endpoint for listing available payment methods
    """

    permission_classes = [AllowAny]

    @swagger_auto_schema(
        responses={
            200: openapi.Response(
                description="List of available payment methods",
                schema=openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            "value": openapi.Schema(type=openapi.TYPE_STRING, description="Payment method value"),
                            "label": openapi.Schema(type=openapi.TYPE_STRING, description="Payment method display name"),
                            "logo": openapi.Schema(type=openapi.TYPE_STRING, description="Payment method logo URL"),
                            "description": openapi.Schema(type=openapi.TYPE_STRING, description="Payment method description"),
                        },
                    ),
                ),
            ),
        },
        tags=["Order"],
        operation_description="""
        Get list of available payment methods with logos and descriptions.

        **Response includes:**
        - Payment method value (for API requests)
        - Payment method display name (for UI)
        - Payment method logo URL
        - Payment method description

        **Use this endpoint for:**
        - Payment method selection dropdowns
        - Order creation forms
        - Checkout pages
        """,
    )
    def get(self, request, *args, **kwargs):
        # Get active payment gateways from database
        gateways = Gateway.objects.filter(is_active=True).order_by("title")

        payment_methods = []
        for gateway in gateways:
            payment_methods.append(
                {
                    "value": gateway.service,
                    "label": gateway.title,
                    "logo": request.build_absolute_uri(gateway.logo.url) if gateway.logo else None,
                    "description": gateway.description,
                }
            )

        return Response(payment_methods)


class ShippingMethodsView(generics.ListAPIView):
    """
    API endpoint for listing available shipping methods
    """

    permission_classes = [AllowAny]

    @swagger_auto_schema(
        responses={
            200: openapi.Response(
                description="List of active shipping methods",
                schema=openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            "id": openapi.Schema(type=openapi.TYPE_INTEGER, description="Shipping method ID"),
                            "title": openapi.Schema(type=openapi.TYPE_STRING, description="Shipping method title"),
                            "sub_title": openapi.Schema(type=openapi.TYPE_STRING, description="Shipping method sub title"),
                            "price": openapi.Schema(type=openapi.TYPE_INTEGER, description="Shipping cost"),
                        },
                    ),
                ),
            ),
        },
        tags=["Order"],
        operation_description="""
        Get list of active shipping methods.

        **Response includes:**
        - Shipping method ID (for API requests)
        - Shipping method title and description
        - Shipping cost

        **Use this endpoint for:**
        - Shipping method selection dropdowns
        - Order creation forms
        - Checkout pages
        """,
    )
    def get(self, request, *args, **kwargs):
        shipping_methods = Shipping.objects.filter(is_active=True).order_by("price", "title")
        data = [
            {
                "id": shipping.id,
                "title": shipping.title,
                "sub_title": shipping.sub_title,
                "price": shipping.price,
            }
            for shipping in shipping_methods
        ]
        return Response(data)
