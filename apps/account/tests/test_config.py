"""
Test configuration and utilities for the account app tests.
"""

import os
import tempfile

from django.conf import settings
from django.test import override_settings

# Test settings overrides
TEST_SETTINGS = {
    "EMAIL_BACKEND": "django.core.mail.backends.locmem.EmailBackend",
    "CACHES": {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        }
    },
    "MEDIA_ROOT": tempfile.mkdtemp(),
    "STATIC_ROOT": tempfile.mkdtemp(),
    "PASSWORD_HASHERS": [
        "django.contrib.auth.hashers.MD5PasswordHasher",
    ],
}

# Test data constants
TEST_USER_DATA = {
    "username": "testuser",
    "email": "test@example.com",
    "phone_number": "9123456789",
    "full_name": "Test User",
    "password": "testpass123",
}

TEST_ADDRESS_DATA = {
    "title": "Test Address",
    "receiver_name": "John Doe",
    "phone_number": "9123456789",
    "postal_code": "1234567890",
    "address_text": "123 Test Street",
    "is_active": True,
}


# Test utility functions
def create_test_user(**kwargs):
    """Create a test user with default or custom data."""
    from apps.account.models import User

    user_data = TEST_USER_DATA.copy()
    user_data.update(kwargs)

    return User.objects.create_user(**user_data)


def create_test_address(user, **kwargs):
    """Create a test address for a user."""
    from apps.account.models import Address
    from apps.base.models import Province, City

    # Create province and city if not provided
    if "province" not in kwargs:
        province = Province.objects.create(title="Test Province")
        kwargs["province"] = province

    if "city" not in kwargs:
        city = City.objects.create(title="Test City", province=kwargs["province"])
        kwargs["city"] = city

    address_data = TEST_ADDRESS_DATA.copy()
    address_data.update(kwargs)
    address_data["user"] = user

    return Address.objects.create(**address_data)


def create_test_course(**kwargs):
    """Create a test course."""
    from apps.courses.models import Course

    course_data = {"title": "Test Course", "price": 100, "description": "Test course description"}
    course_data.update(kwargs)

    return Course.objects.create(**course_data)


def create_test_product(**kwargs):
    """Create a test product."""
    from apps.shop.models import Product

    product_data = {"title": "Test Product", "price": 50, "description": "Test product description"}
    product_data.update(kwargs)

    return Product.objects.create(**product_data)


def create_test_order(user, **kwargs):
    """Create a test order for a user."""
    from apps.order.models import Order

    order_data = {
        "user": user,
        "status": 1,  # CONFIRMED
    }
    order_data.update(kwargs)

    return Order.objects.create(**order_data)


def create_test_order_item(order, **kwargs):
    """Create a test order item."""
    from apps.order.models import OrderItem

    if "course" not in kwargs and "product" not in kwargs:
        # Create a default course if neither course nor product is provided
        course = create_test_course()
        kwargs["course"] = course

    order_item_data = {
        "order": order,
    }
    order_item_data.update(kwargs)

    return OrderItem.objects.create(**order_item_data)


# Test decorators
def with_test_settings(func):
    """Decorator to apply test settings to a function."""
    return override_settings(**TEST_SETTINGS)(func)


# Test mixins
class TestDataMixin:
    """Mixin providing common test data creation methods."""

    def create_user(self, **kwargs):
        """Create a test user."""
        return create_test_user(**kwargs)

    def create_address(self, user, **kwargs):
        """Create a test address."""
        return create_test_address(user, **kwargs)

    def create_course(self, **kwargs):
        """Create a test course."""
        return create_test_course(**kwargs)

    def create_product(self, **kwargs):
        """Create a test product."""
        return create_test_product(**kwargs)

    def create_order(self, user, **kwargs):
        """Create a test order."""
        return create_test_order(user, **kwargs)

    def create_order_item(self, order, **kwargs):
        """Create a test order item."""
        return create_test_order_item(order, **kwargs)


# Test constants
class TestConstants:
    """Constants used in tests."""

    # User statuses
    USER_ACTIVE = True
    USER_INACTIVE = False
    USER_VERIFIED = True
    USER_UNVERIFIED = False

    # Order statuses
    ORDER_PENDING = 0
    ORDER_CONFIRMED = 1
    ORDER_PROCESSING = 2
    ORDER_SHIPPED = 3
    ORDER_DELIVERED = 4
    ORDER_CANCELLED = 5

    # Address statuses
    ADDRESS_ACTIVE = True
    ADDRESS_INACTIVE = False

    # Phone numbers
    VALID_PHONE = "9123456789"
    PERSIAN_PHONE = "۰۹۱۲۳۴۵۶۷۸۹"
    PHONE_WITH_ZERO = "09123456789"
    PHONE_WITH_PREFIX = "+989123456789"

    # Passwords
    VALID_PASSWORD = "ValidPass123"
    WEAK_PASSWORD = "weak"
    PASSWORD_NO_UPPER = "validpass123"
    PASSWORD_NO_LOWER = "VALIDPASS123"
    PASSWORD_NO_DIGIT = "ValidPass"

    # Emails
    VALID_EMAIL = "test@example.com"
    INVALID_EMAIL = "invalid-email"

    # OTP codes
    VALID_OTP = "1234"
    INVALID_OTP = "0000"
    DEBUG_OTP = "1234"  # Default OTP in debug mode
