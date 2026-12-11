import string

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.cache import cache
from django.db import models
from django.db.models import Max
from django.utils.crypto import get_random_string
from django.utils.translation import gettext_lazy as _

from apps.base.models import City, Province
from apps.courses.models import Course
from apps.order.models import OrderItem
from core.models import BaseModel

from .managers import UserManager


def generate_reset_password_token():
    return get_random_string(50, string.ascii_letters)


DEBUG = getattr(settings, "DEBUG", False)


class OTPMixin:
    """
    OTP Mixin
    methods
        - set_otp: generate random otp in `OTP_LENGTH` conf length store otp in redis
        - get_otp: returns otp code
        - check_otp: check otp value otp code in redis
    """

    OTP_LENGTH: int = 4
    # as seconds
    OTP_EXPIRE_TIME: int = 120

    @property
    def __key(self) -> str:
        return "otp_%s" % self.pk

    def set_otp(self) -> str:
        """
        Set Otp Method
        returns Otp in digits format`
        """
        length = self.OTP_LENGTH
        otp = get_random_string(length=length, allowed_chars=string.digits)
        value = otp
        cache.set(self.__key, value, self.OTP_EXPIRE_TIME)
        return otp

    def check_otp(self, value: str) -> bool:
        """
        Check Otp Method
        returns Bool object
        """
        otp = self.get_otp()
        # Use Default OTP On Staging
        if DEBUG and value != otp:
            otp = "1234"

        return otp == value

    def get_otp(self) -> str | None:
        """
        Returns assigned otp value
        """
        return cache.get(self.__key)


class User(OTPMixin, AbstractUser):
    email = models.EmailField(_("Email"), max_length=254, blank=True, null=True)
    phone_number = models.CharField(_("Phone Number"), max_length=15, blank=True, null=True, unique=True)
    is_verified_email = models.BooleanField(_("Is Verified Email"), default=False)
    # we use it to accept users to change their password
    reset_password_token = models.CharField(
        _("Reset Password Token"),
        max_length=60,
        null=True,
        blank=True,
        default=None,
        unique=True,
        editable=False,
    )
    # Override first_name and last_name to make them optional
    first_name = models.CharField(_("First Name"), max_length=150, blank=True, null=True)
    last_name = models.CharField(_("Last Name"), max_length=150, blank=True, null=True)

    EMAIL_FIELD = "email"

    USERNAME_FIELD = "username"

    objects = UserManager()

    class Meta:
        verbose_name = _("User")
        verbose_name_plural = _("Users")

    def __str__(self):
        return self.full_name or self.username

    @property
    def full_name(self):
        return " ".join(part for part in [self.first_name, self.last_name] if part).strip()

    @full_name.setter
    def full_name(self, value):
        value = " ".join(value.split()) if value else ""
        if not value:
            self.first_name = ""
            self.last_name = ""
            return

        first_name, _, last_name = value.partition(" ")
        self.first_name = first_name
        self.last_name = last_name

    @property
    def is_completed_profile(self):
        user_fields = [
            self.full_name,
            self.email,
            self.phone_number,
        ]

        return all(user_fields)

    def set_reset_password_token(self) -> str:
        self.reset_password_token = generate_reset_password_token()
        self.save()
        return self.reset_password_token

    def verify_email(self) -> None:
        self.is_verified_email = True
        self.save()

    @property
    def active_address(self):
        """Get the user's active address."""
        return self.addresses.filter(is_active=True).first()

    @property
    def has_complete_shipping_info(self):
        """Check if user has complete profile and address information for shipping."""
        active_address = self.active_address
        return (
            self.full_name
            and active_address
            and active_address.city
            and active_address.province
            and active_address.address_text
            and active_address.postal_code
        )

    def get_shipping_info(self):
        """Get shipping information from user profile and active address."""
        if not self.has_complete_shipping_info:
            return None

        active_address = self.active_address
        return {
            "full_name": self.full_name,
            "phone_number": self.phone_number,
            "email": self.email,
            "city": active_address.city,
            "province": active_address.province,
            "address_text": active_address.address_text,
            "postal_code": active_address.postal_code,
        }

    def get_user_courses(self):
        """Get all courses the user has access to (bought and tracked)."""
        # Get bought courses with order creation date
        bought_courses = (
            Course.objects.filter(
                order_items__order__user=self,
                order_items__order__status__in=[1, 2, 3, 4],  # CONFIRMED, PROCESSING, SHIPPED, DELIVERED
            )
            .annotate(bought_date=Max("order_items__order__created_at"))
            .distinct()
        )

        # Get tracked courses with tracking creation date
        tracked_courses = Course.objects.filter(tracks__user=self).annotate(tracked_date=Max("tracks__created_at")).distinct()

        # Combine and remove duplicates
        all_courses = list(bought_courses) + list(tracked_courses)
        unique_courses = list({course.id: course for course in all_courses}.values())

        # Sort by the most recent activity (bought_date or tracked_date)
        def get_latest_date(course):
            bought_date = getattr(course, "bought_date", None)
            tracked_date = getattr(course, "tracked_date", None)

            if bought_date and tracked_date:
                return max(bought_date, tracked_date)
            elif bought_date:
                return bought_date
            elif tracked_date:
                return tracked_date
            else:
                return course.created_at

        # Sort by latest activity date (most recent first)
        unique_courses.sort(key=get_latest_date, reverse=True)

        return unique_courses

    def get_user_bought_courses(self):
        """Get only courses the user has purchased (bought courses)."""
        # Get bought courses with order creation date
        bought_courses = (
            Course.objects.filter(
                order_items__order__user=self,
                order_items__order__status__in=[1, 2, 3, 4],  # CONFIRMED, PROCESSING, SHIPPED, DELIVERED
            )
            .annotate(bought_date=Max("order_items__order__created_at"))
            .distinct()
            .order_by("-bought_date")
        )

        return bought_courses

    def get_user_product_order_items(self):
        """Get all product order items the user has purchased."""

        # Get all product order items for the user with related data
        # Include orders with status: CONFIRMED, PROCESSING, SHIPPED, DELIVERED, CANCELLED
        # Order by order item creation date (most recent first)
        order_items = (
            OrderItem.objects.filter(
                order__user=self,
                order__status__in=[1, 2, 3, 4, 5],  # CONFIRMED, PROCESSING, SHIPPED, DELIVERED, CANCELLED
                product__isnull=False,  # Only products, not courses
            )
            .select_related("order", "order__discount", "product")
            .order_by("-created_at")
        )  # Most recent order items first

        return order_items


class Address(BaseModel):
    """
    User address model for ordering purposes.
    Users can have multiple addresses and set one as active.
    """

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="addresses", verbose_name=_("User"))
    title = models.CharField(
        _("Address Title"), max_length=100, blank=True, null=True, help_text=_("e.g., Home, Office, University")
    )
    receiver_name = models.CharField(_("Receiver Name"), max_length=100, blank=True, null=True)
    phone_number = models.CharField(_("Phone Number"), max_length=15, blank=True, null=True)
    province = models.ForeignKey(Province, on_delete=models.SET_NULL, null=True, blank=True, verbose_name=_("Province"))
    city = models.ForeignKey(City, on_delete=models.SET_NULL, null=True, blank=True, verbose_name=_("City"))
    postal_code = models.CharField(_("Postal Code"), max_length=10, blank=True, null=True)
    address_text = models.TextField(_("Address Text"), blank=True, null=True, help_text=_("Full address as text"))
    is_active = models.BooleanField(
        _("Is Active Address"), default=False, help_text=_("Only one address can be active per user")
    )
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)

    class Meta:
        verbose_name = _("Address")
        verbose_name_plural = _("Addresses")
        ordering = ["-is_active", "-created_at"]

    def __str__(self):
        return f"{self.user.username} - {self.title or 'Default Address'}"

    def save(self, *args, **kwargs):
        """
        Ensure only one address is active per user.
        """
        if self.is_active:
            # Set all other addresses of this user to inactive
            Address.objects.filter(user=self.user, is_active=True).exclude(pk=self.pk).update(is_active=False)
        super().save(*args, **kwargs)

    @property
    def full_address(self):
        """Return formatted full address."""
        if self.address_text:
            return self.address_text

        city_name = self.city.title if self.city else ""
        province_name = self.province.title if self.province else ""

        return f"{city_name}, {province_name} - {self.postal_code or ''}"


# proxy models


class AdminUserProxy(User):
    class Meta:
        proxy = True
        verbose_name = _("admin user")
        verbose_name_plural = _("admin users")


class NormalUserProxy(User):
    class Meta:
        proxy = True
        verbose_name = _("Normal user")
        verbose_name_plural = _("Normal users")

    class NormalUserManager(UserManager):
        def get_queryset(self):
            return (
                super()
                .get_queryset()
                .filter(is_staff=False)
                .exclude(is_superuser=True)
                .exclude(groups__name__in=["Writer", "Teacher"])
            )

    objects = NormalUserManager()


class NewUserProxy(User):
    class Meta:
        proxy = True
        verbose_name = _("new users")
        verbose_name_plural = _("new users")


class TeacherUserProxy(User):
    class Meta:
        proxy = True
        verbose_name = _("Teacher user")
        verbose_name_plural = _("Teacher users")

    class TeacherUserManager(UserManager):
        def get_queryset(self):
            return super().get_queryset().filter(groups__name="Teacher", is_staff=True)

    objects = TeacherUserManager()


class WriterUserProxy(User):
    class Meta:
        proxy = True
        verbose_name = _("Writer user")
        verbose_name_plural = _("Writer users")

    class WriterUserManager(UserManager):
        def get_queryset(self):
            return super().get_queryset().filter(groups__name="Writer", is_staff=True)

    objects = WriterUserManager()


class CustomerUserProxy(User):
    class Meta:
        proxy = True
        verbose_name = _("Customer user")
        verbose_name_plural = _("Customer users")

    class CustomerUserManager(UserManager):
        def get_queryset(self):
            """Return only users who have placed orders."""
            return (
                super()
                .get_queryset()
                .filter(
                    orders__status__in=[1, 2, 3, 4, 5]  # CONFIRMED, PROCESSING, SHIPPED, DELIVERED, CANCELLED
                )
                .distinct()
            )

    objects = CustomerUserManager()
