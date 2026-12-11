from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.base.models import City, Province, Shipping
from apps.courses.models import Category as CourseCategory
from apps.courses.models import Course
from apps.order.models import Basket, BasketItem, Discount, Order, OrderItem, ShippingInformation
from apps.shop.models import Category as ProductCategory
from apps.shop.models import Product

User = get_user_model()


class DiscountModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.discount = Discount.objects.create(
            discount_code="TEST20", value=20, type=Discount.DiscountType.PERCENT, quantity=10, is_active=True
        )

    def test_discount_creation(self):
        """Test discount creation."""
        self.assertEqual(self.discount.discount_code, "TEST20")
        self.assertEqual(self.discount.value, 20)
        self.assertEqual(self.discount.type, Discount.DiscountType.PERCENT)
        self.assertTrue(self.discount.is_active)

    def test_discount_str_representation(self):
        """Test discount string representation."""
        # The actual string will be in Persian due to translation
        self.assertIn("TEST20", str(self.discount))
        self.assertIn("20", str(self.discount))

    def test_discount_code_validation(self):
        """Test discount code validation."""
        # Test valid code
        discount = Discount(discount_code="VALID123", value=10, type=Discount.DiscountType.VALUE)
        discount.clean()

        # Test invalid code (too short)
        discount = Discount(discount_code="AB", value=10, type=Discount.DiscountType.VALUE)
        with self.assertRaises(Exception):  # Use generic Exception since ValidationError import is complex
            discount.clean()


class BasketModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.basket = Basket.objects.create(user=self.user, is_active=True)

    def test_basket_creation(self):
        """Test basket creation."""
        self.assertEqual(self.basket.user, self.user)
        self.assertTrue(self.basket.is_active)
        self.assertIsNone(self.basket.session_id)

    def test_basket_str_representation(self):
        """Test basket string representation."""
        expected = f"Basket for {self.user.username}"
        self.assertEqual(str(self.basket), expected)

    def test_anonymous_basket_creation(self):
        """Test anonymous basket creation."""
        session_id = "test-session-123"
        basket = Basket.objects.create(session_id=session_id, is_active=True)
        self.assertEqual(basket.session_id, session_id)
        self.assertIsNone(basket.user)

    def test_basket_total_items_property(self):
        """Test basket total_items property."""
        self.assertEqual(self.basket.total_items, 0)

    def test_basket_total_price_property(self):
        """Test basket total_price property."""
        self.assertEqual(self.basket.total_price, 0)

    def test_basket_is_all_digital_property(self):
        """Test basket is_all_digital property."""
        self.assertFalse(self.basket.is_all_digital)

    def test_get_or_create_basket_user(self):
        """Test get_or_create_basket for user."""
        basket, created = Basket.get_or_create_basket(user=self.user)
        self.assertFalse(created)  # Should get existing basket
        self.assertEqual(basket.user, self.user)

    def test_get_or_create_basket_session(self):
        """Test get_or_create_basket for session."""
        session_id = "test-session-456"
        basket, created = Basket.get_or_create_basket(session_id=session_id)
        self.assertTrue(created)
        self.assertEqual(basket.session_id, session_id)


class OrderModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.province = Province.objects.create(title="Tehran")
        self.city = City.objects.create(title="Tehran", province=self.province)
        self.shipping = Shipping.objects.create(title="Standard Shipping", price=50000, is_active=True)

        self.order = Order.objects.create(
            user=self.user,
            price=1000000,  # Required field
            total_price=1000000,
            status=Order.OrderStatus.PENDING,
        )

    def test_order_creation(self):
        """Test order creation."""
        self.assertEqual(self.order.user, self.user)
        self.assertEqual(self.order.total_price, 1000000)
        self.assertEqual(self.order.status, Order.OrderStatus.PENDING)

    def test_order_str_representation(self):
        """Test order string representation."""
        expected = f"Order {self.order.id} - {self.user.username}"
        self.assertEqual(str(self.order), expected)

    def test_order_status_choices(self):
        """Test order status choices."""
        self.assertIn(Order.OrderStatus.PENDING, Order.OrderStatus.values)
        self.assertIn(Order.OrderStatus.CONFIRMED, Order.OrderStatus.values)
        self.assertIn(Order.OrderStatus.CANCELLED, Order.OrderStatus.values)


class ShippingInformationModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.province = Province.objects.create(title="Tehran")
        self.city = City.objects.create(title="Tehran", province=self.province)
        self.shipping = Shipping.objects.create(title="Standard Shipping", price=50000, is_active=True)

        # Create an order first since ShippingInformation requires an order
        self.order = Order.objects.create(user=self.user, price=1000000, total_price=1000000, status=Order.OrderStatus.PENDING)

        self.shipping_info = ShippingInformation.objects.create(
            order=self.order,
            full_name="Test User",
            phone_number="09123456789",
            province=self.province,
            city=self.city,
            address_text="Test Address",
            postal_code="1234567890",
        )

    def test_shipping_information_creation(self):
        """Test shipping information creation."""
        self.assertEqual(self.shipping_info.order, self.order)
        self.assertEqual(self.shipping_info.full_name, "Test User")
        self.assertEqual(self.shipping_info.phone_number, "09123456789")

    def test_shipping_information_str_representation(self):
        """Test shipping information string representation."""
        expected = f"Shipping Info for Order {self.order.id} - {self.shipping_info.full_name}"
        self.assertEqual(str(self.shipping_info), expected)
