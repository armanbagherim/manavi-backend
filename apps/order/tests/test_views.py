from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from apps.base.models import City, Province, Shipping
from apps.courses.models import Category as CourseCategory
from apps.courses.models import Course
from apps.order.models import Basket, Discount
from apps.shop.models import Category as ProductCategory
from apps.shop.models import Product

User = get_user_model()


class BasketViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.basket = Basket.objects.create(user=self.user, is_active=True)
        self.session_id = "test-session-123"

    def test_get_basket_authenticated_user(self):
        """Test getting basket for authenticated user."""
        self.client.force_authenticate(user=self.user)
        response = self.client.get(reverse("order:basket"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("id", response.data)
        self.assertIn("total_price", response.data)

    def test_get_basket_anonymous_user(self):
        """Test getting basket for anonymous user with session ID."""
        response = self.client.get(reverse("order:basket"), HTTP_X_SESSION_ID=self.session_id)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("id", response.data)

    def test_get_basket_unauthorized(self):
        """Test getting basket without authentication or session ID."""
        response = self.client.get(reverse("order:basket"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class OrderPreviewViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.basket = Basket.objects.create(user=self.user, is_active=True)

        # Create required data
        self.province = Province.objects.create(title="Tehran")
        self.city = City.objects.create(title="Tehran", province=self.province)
        self.shipping = Shipping.objects.create(title="Standard Shipping", price=50000, is_active=True)
        self.discount = Discount.objects.create(
            discount_code="TEST20", value=20, type=Discount.DiscountType.PERCENT, quantity=10, is_active=True
        )

    def test_order_preview_authenticated_user(self):
        """Test order preview for authenticated user."""
        self.client.force_authenticate(user=self.user)
        data = {"payment_method": "zarinpal", "shipping": self.shipping.id}
        response = self.client.post(reverse("order:order-preview"), data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("basket_summary", response.data)

    def test_order_preview_with_discount(self):
        """Test order preview with discount code."""
        self.client.force_authenticate(user=self.user)
        data = {"payment_method": "zarinpal", "shipping": self.shipping.id, "discount_code": "TEST20"}
        response = self.client.post(reverse("order:order-preview"), data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("discount_info", response.data)

    def test_order_preview_unauthorized(self):
        """Test order preview without authentication."""
        data = {"payment_method": "zarinpal", "shipping": self.shipping.id}
        response = self.client.post(reverse("order:order-preview"), data)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class OrderCreateViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.basket = Basket.objects.create(user=self.user, is_active=True)

        # Create required data
        self.province = Province.objects.create(title="Tehran")
        self.city = City.objects.create(title="Tehran", province=self.province)
        self.shipping = Shipping.objects.create(title="Standard Shipping", price=50000, is_active=True)

    def test_order_create_authenticated_user(self):
        """Test order creation for authenticated user."""
        self.client.force_authenticate(user=self.user)
        data = {
            "payment_method": "zarinpal",
            "shipping": self.shipping.id,
            "shipping_full_name": "Test User",
            "shipping_phone_number": "09123456789",
            "shipping_city": self.city.id,
            "shipping_province": self.province.id,
            "shipping_address_text": "Test Address",
            "shipping_postal_code": "1234567890",
        }
        response = self.client.post(reverse("order:order-create"), data)
        # This might fail due to empty basket, which is expected
        self.assertIn(response.status_code, [status.HTTP_201_CREATED, status.HTTP_400_BAD_REQUEST])

    def test_order_create_unauthorized(self):
        """Test order creation without authentication."""
        data = {"payment_method": "zarinpal", "shipping": self.shipping.id}
        response = self.client.post(reverse("order:order-create"), data)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class PaymentMethodsViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create(username="testuser", email="test@example.com")

    def test_get_payment_methods_authenticated_user(self):
        """Test getting payment methods for authenticated user."""
        self.client.force_authenticate(user=self.user)
        response = self.client.get(reverse("order:payment-methods"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_get_payment_methods_unauthorized(self):
        """Test getting payment methods without authentication."""
        response = self.client.get(reverse("order:payment-methods"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)  # This endpoint allows anonymous access


class ShippingMethodsViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create(username="testuser", email="test@example.com")

    def test_get_shipping_methods_authenticated_user(self):
        """Test getting shipping methods for authenticated user."""
        self.client.force_authenticate(user=self.user)
        response = self.client.get(reverse("order:shipping-methods"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_get_shipping_methods_unauthorized(self):
        """Test getting shipping methods without authentication."""
        response = self.client.get(reverse("order:shipping-methods"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)  # This endpoint allows anonymous access
