from django.contrib.contenttypes.models import ContentType
from django.db.models import Count, Q
from django.utils.translation import gettext_lazy as _
from drf_yasg.utils import swagger_serializer_method
from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from apps.base.models import City, Favorite, Province
from apps.courses.models import Course
from apps.messaging.models import UserMessage
from apps.messaging.sms import send_tokened_sms
from apps.order.models import Basket, Order, OrderItem

from .models import Address, User
from .utils import process_phone_number


def validate_password(password):
    """
    Validate password strength.
    """
    if len(password) < 8:
        raise serializers.ValidationError(_("Password must be at least 8 characters long."))
    if not any(c.isupper() for c in password):
        raise serializers.ValidationError(_("Password must contain at least one uppercase letter."))
    if not any(c.islower() for c in password):
        raise serializers.ValidationError(_("Password must contain at least one lowercase letter."))
    if not any(c.isdigit() for c in password):
        raise serializers.ValidationError(_("Password must contain at least one digit."))


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField(
        validators=[
            UniqueValidator(
                queryset=User.objects.all(),
                message=_("A user with this email already exists."),
            )
        ]
    )
    password = serializers.CharField(validators=[validate_password])
    full_name = serializers.CharField(max_length=150)

    def validate_email(self, value):
        # Check if user exists and is verified
        user = User.objects.filter(email=value, is_verified_email=True).first()
        if user:
            raise serializers.ValidationError(_("A user with this email already exists."))
        return value


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "phone_number",
            "full_name",
            "first_name",
            "last_name",
            "is_verified_email",
            "is_completed_profile",
        )
        read_only_fields = ("id", "is_verified_email", "is_completed_profile")


class AddressSerializer(serializers.ModelSerializer):
    """Serializer for creating and updating addresses."""

    class Meta:
        model = Address
        fields = (
            "id",
            "title",
            "receiver_name",
            "phone_number",
            "province",
            "city",
            "postal_code",
            "address_text",
            "is_active",
            "created_at",
        )
        read_only_fields = ("id", "created_at")

    def validate_phone_number(self, value):
        """Validate phone number format."""
        if value:
            processed_phone = process_phone_number(value)
            if len(processed_phone) != 10:
                raise serializers.ValidationError(_("Wrong Phone Number,Please check it again"))
        return value

    def validate_postal_code(self, value):
        """Validate postal code format (Iranian postal codes are 10 digits)."""
        if not value:
            raise serializers.ValidationError(_("Postal code cannot be empty."))

        # Convert Persian numbers to English
        persian_to_english = {
            "۰": "0",
            "۱": "1",
            "۲": "2",
            "۳": "3",
            "۴": "4",
            "۵": "5",
            "۶": "6",
            "۷": "7",
            "۸": "8",
            "۹": "9",
        }
        for persian_digit, english_digit in persian_to_english.items():
            value = value.replace(persian_digit, english_digit)

        # Remove any non-digit characters
        value = "".join(filter(str.isdigit, value))

        if len(value) != 10:
            raise serializers.ValidationError(_("Postal code must be exactly 10 digits."))

        return value

    def validate_city(self, value):
        """Validate city selection."""
        if value and not City.objects.filter(id=value.id, is_active=True).exists():
            raise serializers.ValidationError(_("Invalid city selected."))
        return value

    def validate_province(self, value):
        """Validate province selection."""
        if value and not Province.objects.filter(id=value.id, is_active=True).exists():
            raise serializers.ValidationError(_("Invalid province selected."))
        return value

    def validate(self, data):
        """Validate that city belongs to province if both are provided."""
        city = data.get("city")
        province = data.get("province")

        if city and province and city.province != province:
            raise serializers.ValidationError(_("Selected city does not belong to the selected province."))

        return data


class AddressListSerializer(serializers.ModelSerializer):
    """Serializer for listing addresses with minimal fields."""

    province_title = serializers.CharField(source="province.title", read_only=True)
    city_title = serializers.CharField(source="city.title", read_only=True)

    class Meta:
        model = Address
        fields = (
            "id",
            "title",
            "receiver_name",
            "phone_number",
            "province_title",
            "city_title",
            "postal_code",
            "address_text",
            "is_active",
            "created_at",
        )
        read_only_fields = ("id", "created_at")


class SetActiveAddressSerializer(serializers.Serializer):
    """Serializer for setting an address as active."""

    address_id = serializers.IntegerField()

    def validate_address_id(self, value):
        """Validate that the address exists and belongs to the user."""
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            raise serializers.ValidationError(_("User must be authenticated."))

        try:
            address = Address.objects.get(id=value, user=request.user)
        except Address.DoesNotExist:
            raise serializers.ValidationError(_("Address not found or doesn't belong to you."))

        return value


class ActiveAddressSerializer(serializers.ModelSerializer):
    """Serializer for managing the active address with only required fields."""

    class Meta:
        model = Address
        fields = (
            "address_text",
            "postal_code",
            "city",
            "province",
        )

    def validate_address_text(self, value):
        """Validate address text format and length."""
        if not value or not value.strip():
            raise serializers.ValidationError(_("Address text cannot be empty."))

        # Remove extra whitespace
        value = " ".join(value.split())

        if len(value) < 10:
            raise serializers.ValidationError(_("Address must be at least 10 characters long."))

        if len(value) > 500:
            raise serializers.ValidationError(_("Address cannot exceed 500 characters."))

        return value

    def validate_postal_code(self, value):
        """Validate postal code format (Iranian postal codes are 10 digits)."""
        if not value:
            raise serializers.ValidationError(_("Postal code cannot be empty."))

        # Convert Persian numbers to English
        persian_to_english = {
            "۰": "0",
            "۱": "1",
            "۲": "2",
            "۳": "3",
            "۴": "4",
            "۵": "5",
            "۶": "6",
            "۷": "7",
            "۸": "8",
            "۹": "9",
        }
        for persian_digit, english_digit in persian_to_english.items():
            value = value.replace(persian_digit, english_digit)

        # Remove any non-digit characters
        value = "".join(filter(str.isdigit, value))

        if len(value) != 10:
            raise serializers.ValidationError(_("Postal code must be exactly 10 digits."))

        return value

    def validate_city(self, value):
        """Validate city selection."""
        if value and not City.objects.filter(id=value.id, is_active=True).exists():
            raise serializers.ValidationError(_("Invalid city selected."))
        return value

    def validate_province(self, value):
        """Validate province selection."""
        if value and not Province.objects.filter(id=value.id, is_active=True).exists():
            raise serializers.ValidationError(_("Invalid province selected."))
        return value

    def validate(self, data):
        """Validate that city belongs to province if both are provided."""
        city = data.get("city")
        province = data.get("province")

        if city and province and city.province != province:
            raise serializers.ValidationError(_("Selected city does not belong to the selected province."))

        return data

    def update(self, instance, validated_data):
        # Always keep active
        validated_data["is_active"] = True
        return super().update(instance, validated_data)


class LoginSerializer(serializers.Serializer):
    phone_number = serializers.CharField(max_length=14)

    def validate_phone_number(self, value):
        processed_phone_number = process_phone_number(value)
        if len(processed_phone_number) != 10:
            raise serializers.ValidationError(_("Wrong Phone Number,Please check it again"))
        return processed_phone_number

    @swagger_serializer_method(serializer_or_field=serializers.CharField)
    def create_or_update_user(self, phone_number):
        # Try to get existing user first
        try:
            user = User.objects.get(phone_number=phone_number)
            created = False
        except User.DoesNotExist:
            # Create new user with username set to phone number
            user = User.objects.create(phone_number=phone_number, username=phone_number)
            created = True

        otp = user.set_otp()
        send_tokened_sms(phone_number, "verifycode", [otp])
        return user, created, otp


class VerifyOTPSerializer(serializers.Serializer):
    phone_number = serializers.CharField(max_length=14)
    otp = serializers.CharField(max_length=4)

    def validate_phone_number(self, value):
        processed_phone_number = process_phone_number(value)
        if len(processed_phone_number) != 10:
            raise serializers.ValidationError(_("Wrong Phone Number,Please check it again"))
        return processed_phone_number

    def validate(self, data):
        phone_number = data["phone_number"]
        otp = data["otp"]

        try:
            user = User.objects.get(phone_number=phone_number)
        except User.DoesNotExist:
            raise serializers.ValidationError(_("User with this phone number does not exist."))

        if not user.check_otp(otp):
            raise serializers.ValidationError(_("Invalid OTP."))

        data["user"] = user
        return data

    def get_tokens_for_user(self, user):
        from rest_framework_simplejwt.tokens import RefreshToken

        refresh = RefreshToken.for_user(user)
        return {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }


class RequestOtpSerializer(serializers.Serializer):
    email = serializers.EmailField()


class RegisterConfirmSerializer(serializers.Serializer):
    email = serializers.EmailField()
    code = serializers.CharField(max_length=4)

    def validate_email(self, value):
        user = User.objects.filter(email=value).last()
        if not user:
            raise serializers.ValidationError(_("User with this email does not exist."))
        if user.is_verified_email:
            raise serializers.ValidationError(_("User is already verified."))
        return value

    def validate(self, data):
        email = data["email"]
        code = data["code"]
        user = User.objects.filter(email=email).last()
        if not user or not user.check_otp(code):
            raise serializers.ValidationError(_("Invalid OTP."))
        data["user"] = user
        return data

    def get_tokens_for_user(self, user):
        from rest_framework_simplejwt.tokens import RefreshToken

        refresh = RefreshToken.for_user(user)
        return {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }


class ResetPasswordRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        user = User.objects.filter(email=value).last()
        if not user:
            raise serializers.ValidationError(_("User with this email does not exist."))
        return value


class ResetPasswordConfirmSerializer(serializers.Serializer):
    email = serializers.EmailField()
    code = serializers.CharField(max_length=4)

    def validate_email(self, value):
        user = User.objects.filter(email=value).last()
        if not user:
            raise serializers.ValidationError(_("User with this email does not exist."))
        return value

    def validate(self, data):
        email = data["email"]
        code = data["code"]
        user = User.objects.filter(email=email).last()
        if not user or not user.check_otp(code):
            raise serializers.ValidationError(_("Invalid OTP."))
        data["user"] = user
        return data


class ResetPasswordSetPasswordSerializer(serializers.Serializer):
    token = serializers.CharField()
    password = serializers.CharField(validators=[validate_password])


class ProfileUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating user profile information including address."""

    full_name = serializers.CharField(max_length=150, required=False)
    phone_number = serializers.CharField(read_only=True)  # Show but don't allow editing

    # Address fields
    address_text = serializers.CharField(required=False, allow_blank=True, max_length=500)
    postal_code = serializers.CharField(required=False, allow_blank=True, max_length=10)
    city = serializers.PrimaryKeyRelatedField(queryset=City.objects.all(), required=False, allow_null=True)
    province = serializers.PrimaryKeyRelatedField(queryset=Province.objects.all(), required=False, allow_null=True)

    # Custom fields
    unseen_messages_count = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "full_name",
            "email",
            "phone_number",
            "address_text",
            "postal_code",
            "city",
            "province",
            "unseen_messages_count",
        )
        read_only_fields = ("id", "phone_number")

    def get_unseen_messages_count(self, obj):
        """Get the count of unseen in-app messages for the user."""
        return UserMessage.objects.filter(user=obj, send_in_app=True, is_seen=False).count()

    def to_representation(self, instance):
        """Populate address fields from user's active address when retrieving profile."""
        data = super().to_representation(instance)

        # Get the user's active address
        active_address = instance.active_address

        if active_address:
            # Populate address fields from active address
            data["address_text"] = active_address.address_text or ""
            data["postal_code"] = active_address.postal_code or ""
            data["city"] = {"id": active_address.city.id, "title": active_address.city.title} if active_address.city else None
            data["province"] = (
                {"id": active_address.province.id, "title": active_address.province.title} if active_address.province else None
            )
        else:
            # Set default values if no active address exists
            data["address_text"] = ""
            data["postal_code"] = ""
            data["city"] = None
            data["province"] = None

        return data

    def validate_full_name(self, value):
        """Validate full name format and length."""
        if not value or not value.strip():
            raise serializers.ValidationError(_("Full name cannot be empty."))

        # Remove extra whitespace
        value = " ".join(value.split())

        if len(value) < 2:
            raise serializers.ValidationError(_("Full name must be at least 2 characters long."))

        if len(value) > 150:
            raise serializers.ValidationError(_("Full name cannot exceed 150 characters."))

        # Check for valid characters (letters, spaces, and common Persian/Arabic characters)
        import re

        if not re.match(r"^[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFFa-zA-Z\s]+$", value):
            raise serializers.ValidationError(_("Full name contains invalid characters."))

        return value

    def validate_email(self, value):
        """Validate email format and uniqueness."""
        if not value:
            raise serializers.ValidationError(_("Please enter a valid email address."))

        # Check if email is already taken by another user
        if User.objects.filter(email=value).exclude(pk=self.instance.pk if self.instance else None).exists():
            raise serializers.ValidationError(_("A user with this email already exists."))

        return value

    def validate_address_text(self, value):
        """Validate address text format and length."""
        if value and value.strip():
            # Remove extra whitespace
            value = " ".join(value.split())

            if len(value) < 10:
                raise serializers.ValidationError(_("Address must be at least 10 characters long."))

            if len(value) > 500:
                raise serializers.ValidationError(_("Address cannot exceed 500 characters."))

        return value

    def validate_postal_code(self, value):
        """Validate postal code format (Iranian postal codes are 10 digits)."""
        if value:
            # Convert Persian numbers to English
            persian_to_english = {
                "۰": "0",
                "۱": "1",
                "۲": "2",
                "۳": "3",
                "۴": "4",
                "۵": "5",
                "۶": "6",
                "۷": "7",
                "۸": "8",
                "۹": "9",
            }
            for persian_digit, english_digit in persian_to_english.items():
                value = value.replace(persian_digit, english_digit)

            # Remove any non-digit characters
            value = "".join(filter(str.isdigit, value))

            if len(value) != 10:
                raise serializers.ValidationError(_("Postal code must be exactly 10 digits."))

        return value

    def validate_city(self, value):
        """Validate city selection."""
        if value and not City.objects.filter(id=value.id).exists():
            raise serializers.ValidationError(_("Invalid city selected."))
        return value

    def validate_province(self, value):
        """Validate province selection."""
        if value and not Province.objects.filter(id=value.id).exists():
            raise serializers.ValidationError(_("Invalid province selected."))
        return value

    def validate(self, data):
        """Validate that city belongs to province if both are provided."""
        city = data.get("city")
        province = data.get("province")

        # Get user's current active address
        user = self.instance
        current_address = user.active_address if user else None
        current_province = current_address.province if current_address else None

        # Check if province is changing and clear city if it is
        if city is None and province and current_province and province != current_province:
            # Province is changing, clear the city
            data["city"] = None
            city = None

        # Validate the relationship
        if city and province and city.province != province:
            raise serializers.ValidationError(_("Selected city does not belong to the selected province."))

        return data

    def update(self, instance, validated_data):
        """Update user profile and address information."""
        # Extract address fields
        address_fields = {
            "address_text": validated_data.pop("address_text", None),
            "postal_code": validated_data.pop("postal_code", None),
            "city": validated_data.pop("city", None),
            "province": validated_data.pop("province", None),
        }

        # Update user fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        # Update or create address
        if any(address_fields.values()):
            # Get or create active address
            active_address = instance.addresses.filter(is_active=True).first()
            if not active_address:
                active_address = Address.objects.create(user=instance, is_active=True)

            # Update address fields
            for field, value in address_fields.items():
                if value is not None:
                    setattr(active_address, field, value)
            active_address.save()

        return instance


class UserCourseSerializer(serializers.ModelSerializer):
    """Serializer for user's courses."""

    image_url = serializers.SerializerMethodField()
    has_access = serializers.SerializerMethodField()
    progress_percentage = serializers.SerializerMethodField()
    is_favorite = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = [
            "id",
            "title",
            "sub_title",
            "slug",
            "image_url",
            "price",
            "final_price",
            "has_access",
            "progress_percentage",
            "is_favorite",
            "created_at",
        ]

    def get_image_url(self, obj):
        """Return full URL for course image"""
        if obj.image:
            request = self.context.get("request")
            if request:
                return request.build_absolute_uri(obj.image.url)
            return obj.image.url
        return None

    def get_has_access(self, obj):
        """Check if the current user has access to this course."""
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False

        # Check if user has bought the course
        from apps.order.models import OrderItem

        has_bought = OrderItem.objects.filter(
            order__user=request.user,
            course=obj,
            order__status__in=[
                Order.OrderStatus.CONFIRMED,
                Order.OrderStatus.PROCESSING,
                Order.OrderStatus.SHIPPED,
                Order.OrderStatus.DELIVERED,
            ],
        ).exists()

        return has_bought

    def get_is_favorite(self, obj):
        """Check if the current user has favorited this course."""
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False

        # Check if user has favorited the course using the unified Favorite model
        content_type = ContentType.objects.get_for_model(obj)
        return Favorite.objects.filter(
            user=request.user, content_type=content_type, object_id=obj.id, is_favorited=True
        ).exists()

    def get_progress_percentage(self, obj):
        """Calculate course progress percentage."""
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return 0

        # Get total episodes in the course
        total_episodes = obj.chapters.aggregate(total=Count("episodes"))["total"] or 0

        if total_episodes == 0:
            return 0

        # Get watched episodes
        watched_episodes = (
            obj.chapters.aggregate(
                watched=Count(
                    "episodes__tracks", filter=Q(episodes__tracks__user=request.user, episodes__tracks__is_watch=True)
                )
            )["watched"]
            or 0
        )

        return int((watched_episodes / total_episodes) * 100)


class UserOrderItemProductSerializer(serializers.ModelSerializer):
    """Serializer for user's product order items."""

    id = serializers.SerializerMethodField()
    product_title = serializers.CharField(source="product.title", read_only=True)
    product_image_url = serializers.SerializerMethodField()
    order_status = serializers.SerializerMethodField()
    is_favorite = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = [
            "id",
            "product_title",
            "product_image_url",
            "price",
            "total_price",
            "quantity",
            "order_status",
            "is_favorite",
            "created_at",
        ]

    def get_id(self, obj):
        """Return the product ID instead of order item ID"""
        if obj.product:
            return obj.product.id
        return None

    def get_product_image_url(self, obj):
        """Return full URL for product image"""
        if obj.product and obj.product.image:
            request = self.context.get("request")
            if request:
                return request.build_absolute_uri(obj.product.image.url)
            return obj.product.image.url
        return None

    def get_order_status(self, obj):
        """Return the status of the order this item belongs to"""
        if obj.order:
            return {"id": obj.order.status, "name": obj.order.get_status_display()}
        return None

    def get_is_favorite(self, obj):
        """Check if the current user has favorited this product."""
        request = self.context.get("request")
        if not request or not request.user.is_authenticated or not obj.product:
            return False

        # Check if user has favorited the product using the unified Favorite model
        content_type = ContentType.objects.get_for_model(obj.product)
        return Favorite.objects.filter(
            user=request.user, content_type=content_type, object_id=obj.product.id, is_favorited=True
        ).exists()
