import logging

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.shortcuts import render
from django.utils.translation import gettext_lazy as _
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import permissions, status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet, ViewSet

from apps.base.models import Favorite
from apps.order.models import OrderItem

# Import BasketService for basket merging functionality
from apps.order.services import BasketService
from apps.shop.models import Product

from .models import Address
from .serializers import (
    AddressListSerializer,
    AddressSerializer,
    LoginSerializer,
    ProfileUpdateSerializer,
    RegisterConfirmSerializer,
    RegisterSerializer,
    ResetPasswordConfirmSerializer,
    ResetPasswordRequestSerializer,
    ResetPasswordSetPasswordSerializer,
    SetActiveAddressSerializer,
    UserCourseSerializer,
    UserOrderItemProductSerializer,
    UserSerializer,
    VerifyOTPSerializer,
)
from .utils import process_phone_number, send_forget_password_mail, send_verify_email_mail

logger = logging.getLogger(__name__)

User = get_user_model()


def get_or_create_token(user) -> Token:
    t, _ = Token.objects.get_or_create(user=user)
    return t


class LoginView(APIView):
    serializer_class = LoginSerializer

    @swagger_auto_schema(request_body=LoginSerializer, tags=["Account"])
    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            phone_number = serializer.validated_data["phone_number"]
            _user, created, _otp = serializer.create_or_update_user(process_phone_number(phone_number))
            message = _("User created and OTP sent successfully.") if created else _("OTP sent successfully.")
            return Response(
                {"phone_number": phone_number, "message": message},
                status=status.HTTP_200_OK,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class VerifyOTPView(APIView):
    serializer_class = VerifyOTPSerializer

    @swagger_auto_schema(request_body=VerifyOTPSerializer, tags=["Account"])
    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data["user"]
            tokens = serializer.get_tokens_for_user(user)

            # Assign session basket to user after successful OTP verification
            BasketService.assign_session_basket_to_user(request, user)

            # Prepare profile data
            profile_data = {
                "phone_number": user.phone_number,
                "email": user.email,
                "full_name": user.full_name,
                "address_text": user.active_address.address_text if user.active_address else "",
                "postal_code": user.active_address.postal_code if user.active_address else "",
                "city": user.active_address.city.id if user.active_address and user.active_address.city else None,
                "province": user.active_address.province.id if user.active_address and user.active_address.province else None,
                "is_completed_profile": user.is_completed_profile,
            }

            return Response(
                {
                    "message": _("OTP verified successfully."),
                    "tokens": tokens,
                    "profile": profile_data,
                },
                status=status.HTTP_200_OK,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AddressViewSet(ModelViewSet):
    """
    ViewSet for managing user addresses.
    Users can create, read, update, delete their addresses and set one as active.
    """

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = AddressSerializer

    def get_queryset(self):
        """Return addresses belonging to the authenticated user."""
        # Check if this is a schema generation request
        if getattr(self, "swagger_fake_view", False):
            return Address.objects.none()
        return Address.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        """Use different serializers for different actions."""
        if self.action == "list":
            return AddressListSerializer
        return AddressSerializer

    @swagger_auto_schema(tags=["Addresses"])
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Addresses"])
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Addresses"])
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Addresses"])
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Addresses"])
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Addresses"])
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Addresses"])
    @action(detail=False, methods=["post"])
    def set_active(self, request):
        """Set an address as the active address for the user."""
        serializer = SetActiveAddressSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)

        address_id = serializer.validated_data["address_id"]
        address = Address.objects.get(id=address_id, user=request.user)

        # Set this address as active (the save method will handle deactivating others)
        address.is_active = True
        address.save()

        return Response(
            {"message": _("Address set as active successfully."), "address": AddressSerializer(address).data},
            status=status.HTTP_200_OK,
        )

    @swagger_auto_schema(tags=["Addresses"])
    @action(detail=False, methods=["get"])
    def active(self, request):
        """Get the currently active address for the user."""
        try:
            active_address = Address.objects.get(user=request.user, is_active=True)
            return Response(AddressSerializer(active_address).data, status=status.HTTP_200_OK)
        except Address.DoesNotExist:
            return Response({"message": _("No active address found.")}, status=status.HTTP_404_NOT_FOUND)


class ProfileViewSet(ViewSet):
    """
    ViewSet for managing user profile including address information.
    Users can view and update their profile information and address.
    """

    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(tags=["Profile"])
    def retrieve(self, request):
        """Get current user's profile information including address."""
        serializer = ProfileUpdateSerializer(request.user, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        request_body=ProfileUpdateSerializer,
        tags=["Profile"],
        operation_description="Update user profile information including address. Users can update full_name, email, address_text, postal_code, city, and province. Phone number is read-only.",
    )
    def partial_update(self, request):
        """Update current user's profile information including address."""
        serializer = ProfileUpdateSerializer(request.user, data=request.data, partial=True, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({"message": _("Profile updated successfully.")}, status=status.HTTP_200_OK)

    @swagger_auto_schema(tags=["Profile"])
    @action(detail=False, methods=["get"])
    def courses(self, request):
        """Get the user's bought courses."""
        user_courses = request.user.get_user_bought_courses()
        serializer = UserCourseSerializer(user_courses, many=True, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)

    @swagger_auto_schema(tags=["Profile"])
    @action(detail=False, methods=["get"])
    def order_items(self, request):
        """Get the user's order items (courses and products)."""
        user = request.user

        # Get bought courses only
        user_courses = user.get_user_bought_courses()

        # Get product order items
        product_items = user.get_user_product_order_items()

        # Serialize courses and products
        course_serializer = UserCourseSerializer(user_courses, many=True, context={"request": request})
        product_serializer = UserOrderItemProductSerializer(product_items, many=True, context={"request": request})

        return Response({"courses": course_serializer.data, "products": product_serializer.data}, status=status.HTTP_200_OK)

    @swagger_auto_schema(tags=["Profile"])
    @action(detail=False, methods=["get"])
    def payment_history(self, request):
        """Get the authenticated user's payment transactions."""
        from apps.community.models import Donation
        from apps.payment.models import OrderPaymentRequest, Transaction

        transactions = Transaction.objects.filter(user=request.user).order_by("-created_at")

        data = []
        for transaction in transactions:
            order_id = (
                OrderPaymentRequest.objects.filter(transaction=transaction)
                .values_list("order_id", flat=True)
                .first()
            )
            donation_id = Donation.objects.filter(transaction=transaction).values_list("id", flat=True).first()
            data.append(
                {
                    "id": transaction.id,
                    "amount": str(transaction.amount),
                    "created_at": transaction.created_at,
                    "status": transaction.get_status_display(),
                    "status_code": transaction.status,
                    "description": transaction.note,
                    "reference_id": transaction.reference_id,
                    "order_id": order_id,
                    "donation_id": donation_id,
                }
            )
        return Response(data, status=status.HTTP_200_OK)

    @swagger_auto_schema(tags=["Profile"])
    @action(detail=False, methods=["get"])
    def gratitude_posts(self, request):
        """Get the authenticated user's gratitude wall posts."""
        from apps.community.models import GratitudePost
        from apps.community.serializers import GratitudePostSerializer

        posts = GratitudePost.objects.filter(user=request.user, is_active=True).order_by("-created_at")
        serializer = GratitudePostSerializer(posts, many=True, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)

    @swagger_auto_schema(tags=["Profile"])
    @action(detail=False, methods=["get"])
    def session_attendance(self, request):
        """Get the authenticated user's online session registrations."""
        from apps.community.models import OnlineSession, SessionRegistration

        registrations = (
            SessionRegistration.objects.filter(user=request.user)
            .select_related("session")
            .order_by("-created_at")
        )
        day_labels = dict(OnlineSession.WeekDay.choices)

        data = []
        for registration in registrations:
            session = registration.session
            data.append(
                {
                    "registration_id": registration.id,
                    "session_id": session.id,
                    "title": session.title,
                    "schedule_day": session.schedule_day,
                    "schedule_day_display": day_labels.get(session.schedule_day),
                    "schedule_time": session.schedule_time,
                    "status": registration.status,
                    "attended_at": getattr(registration, "attended_at", None),
                }
            )
        return Response(data, status=status.HTTP_200_OK)

    @swagger_auto_schema(tags=["Profile"])
    @action(detail=False, methods=["get"])
    def favorites(self, request):
        """Get all user's favorite items (courses, posts, products)."""
        # Get all favorites for the user
        favorites = Favorite.objects.filter(user=request.user, is_favorited=True).select_related("content_type")

        # Group favorites by content type
        grouped_favorites = {}

        for favorite in favorites:
            content_type_name = favorite.content_type.model
            if content_type_name not in grouped_favorites:
                grouped_favorites[content_type_name] = []

            try:
                content_obj = favorite.content_object
                if content_obj:
                    # Add basic info (common to all content types)
                    item_data = {
                        "id": content_obj.id,
                        "title": getattr(content_obj, "title", str(content_obj)),
                        "sub_title": getattr(content_obj, "sub_title", ""),
                        "slug": getattr(content_obj, "slug", ""),
                        "image": request.build_absolute_uri(content_obj.image.url)
                        if hasattr(content_obj, "image") and content_obj.image
                        else None,
                    }

                    # Add course-specific fields
                    if content_type_name == "course":
                        if hasattr(content_obj, "price"):
                            item_data["price"] = content_obj.price

                        # Check if user has watched the course
                        from apps.courses.permissions import CoursePermissionMixin

                        item_data["is_watched"] = (
                            content_obj.is_fully_watched_by_user(request.user) if request.user.is_authenticated else False
                        )

                        # Check if user has bought the course
                        item_data["has_bought"] = (
                            CoursePermissionMixin._user_has_purchased_course(request.user, content_obj)
                            if request.user.is_authenticated
                            else False
                        )

                    # Add blog post-specific fields
                    elif content_type_name == "post":
                        if hasattr(content_obj, "published_date"):
                            item_data["published_date"] = content_obj.published_date

                    # Add product-specific fields
                    elif content_type_name == "product":
                        if hasattr(content_obj, "price"):
                            item_data["price"] = content_obj.price

                        # Check if user has bought the product
                        from apps.shop.permissions import ProductPermissionMixin

                        has_bought = (
                            ProductPermissionMixin._user_has_purchased_product(request.user, content_obj)
                            if request.user.is_authenticated
                            else False
                        )
                        item_data["has_bought"] = has_bought

                        # Add order status if product is bought
                        if has_bought and request.user.is_authenticated:
                            from apps.order.models import OrderItem

                            order_item = (
                                OrderItem.objects.filter(order__user=request.user, product=content_obj)
                                .order_by("-created_at")
                                .first()
                            )

                            if order_item:
                                item_data["order_status"] = order_item.order.status

                        # Add product type and quantity
                        if hasattr(content_obj, "type"):
                            item_data["type"] = content_obj.type
                        if hasattr(content_obj, "quantity"):
                            item_data["quantity"] = content_obj.quantity

                    grouped_favorites[content_type_name].append(item_data)
            except Exception as e:
                # Log the exception and skip deleted objects
                logger.warning(f"Failed to process favorite item {favorite.id}: {e}")
                continue

        return Response(grouped_favorites, status=status.HTTP_200_OK)


class AuthView(ViewSet):
    @swagger_auto_schema(request_body=LoginSerializer(), tags=["Account"])
    def login(self, request, *args, **kwargs):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.filter(email=serializer.validated_data["email"], is_verified_email=True).last()
        if user and user.check_password(serializer.validated_data["password"]):
            token = get_or_create_token(user)
            # Assign session basket to user after successful login
            BasketService.assign_session_basket_to_user(request, user)
            return Response({"token": f"Token {token.key}", "user": UserSerializer(user).data})

        return Response(
            {"detail": _("Authentication credential were not provided.")},
            status=status.HTTP_406_NOT_ACCEPTABLE,
        )

    @swagger_auto_schema(request_body=RegisterSerializer(), tags=["Account"])
    def register(self, request, *args, **kwargs):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email: str = serializer.validated_data["email"]
        user = User.objects.filter(email=email).last()

        if user and user.is_verified_email:
            return Response(
                {"detail": _("Email already exists.")},
                status=status.HTTP_406_NOT_ACCEPTABLE,
            )

        elif user and not user.is_verified_email:
            # Delete the User if isn't verified
            user.delete()

        data = {**serializer.validated_data, "is_verified_email": False}

        data["username"] = serializer.validated_data["email"]
        user = User.objects.create(**data)
        user.set_password(data["password"])
        user.save()
        otp = user.set_otp()

        send_verify_email_mail(
            request=request,
            email=user.email,
            code=otp,
            name=user.full_name,
        )

        return Response({"status": "ok"}, status=status.HTTP_200_OK)

    @swagger_auto_schema(request_body=RegisterConfirmSerializer(), tags=["Account"])
    def confirm_email(self, request, *args, **kwargs):
        serializer = RegisterConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email: str = serializer.validated_data["email"]
        code: str = serializer.validated_data["code"]

        user = User.objects.filter(email=email).last()

        if user and user.check_otp(code):
            user.verify_email()
            token = get_or_create_token(user)
            # Assign session basket to user after successful email confirmation
            BasketService.assign_session_basket_to_user(request, user)
            return Response({"token": f"Token {token.key}", "user": UserSerializer(user).data})

        return Response(
            {"detail": _("Authentication credential were not provided.")},
            status=status.HTTP_406_NOT_ACCEPTABLE,
        )

    @swagger_auto_schema(request_body=ResetPasswordRequestSerializer(), tags=["Account"])
    def request_confirm_email(self, request, *args, **kwargs):
        serializer = ResetPasswordRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email: str = serializer.validated_data["email"]

        user = User.objects.filter(email=email).last()

        if user and not user.is_verified_email:
            otp = user.set_otp()
            send_verify_email_mail(
                request=request,
                email=user.email,
                code=otp,
                name=user.full_name,
            )
            return Response({"status": "ok"})

        return Response(
            {"detail": _("Authentication credential were not provided.")},
            status=status.HTTP_406_NOT_ACCEPTABLE,
        )


class ResetPasswordView(ModelViewSet):
    permission_classes = [permissions.AllowAny]

    @swagger_auto_schema(request_body=ResetPasswordRequestSerializer(), tags=["Account"])
    def request_email(self, request, *args, **kwargs):
        serializer = ResetPasswordRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = User.objects.filter(email=serializer.validated_data["email"]).last()
        if user:
            otp = user.set_otp()
            send_forget_password_mail(
                request=request,
                email=user.email,
                code=otp,
                name=user.full_name,
            )

        return Response({"status": "ok"})

    @swagger_auto_schema(request_body=ResetPasswordConfirmSerializer(), tags=["Account"])
    def confirm_email(self, request, *args, **kwargs):
        serializer = ResetPasswordConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.filter(email=serializer.validated_data["email"]).last()
        if user and user.check_otp(serializer.validated_data["code"]):
            token = user.set_reset_password_token()

            return Response({"reset_token": token})

        return Response(
            {"detail": _("Authentication credential were not provided.")},
            status=status.HTTP_406_NOT_ACCEPTABLE,
        )

    @swagger_auto_schema(request_body=ResetPasswordSetPasswordSerializer(), tags=["Account"])
    def update_password(self, request, *args, **kwargs):
        serializer = ResetPasswordSetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.filter(reset_password_token=serializer.validated_data["token"]).last()
        if user:
            user.set_password(serializer.validated_data["password"])
            user.save()
            return Response({"status": "ok"})

        return Response(
            {"detail": _("Authentication credential were not provided.")},
            status=status.HTTP_406_NOT_ACCEPTABLE,
        )
