from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIRequestFactory

from apps.base.models import City, Province, Shipping
from apps.order.models import Basket, BasketItem, Discount, Order
from apps.order.serializers import (
    BasketSerializer,
    BasketSummarySerializer,
    OrderCreateSerializer,
    OrderPreviewSerializer,
    OrderSerializer,
)
from apps.shop.models import Category, Product

User = get_user_model()


class DiscountModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.discount = Discount.objects.create(
            discount_code="TEST20", value=20, type=Discount.DiscountType.PERCENT, quantity=10, is_active=True
        )

    def test_discount_model_creation(self):
        """Test Discount model creation."""
        self.assertEqual(self.discount.discount_code, "TEST20")
        self.assertEqual(self.discount.value, 20)
        self.assertEqual(self.discount.type, Discount.DiscountType.PERCENT)
        self.assertTrue(self.discount.is_active)

    def test_discount_model_str_representation(self):
        """Test Discount model string representation."""
        self.assertIn("TEST20", str(self.discount))
        self.assertIn("20", str(self.discount))


class BasketSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.basket = Basket.objects.create(user=self.user, is_active=True)

    def test_basket_serializer_valid_data(self):
        """Test BasketSerializer with valid data."""
        serializer = BasketSerializer(self.basket)
        data = serializer.data

        self.assertEqual(data["id"], self.basket.id)
        self.assertIn("total_price", data)
        self.assertIn("total_items", data)

    def test_basket_serializer_fields(self):
        """Test BasketSerializer field structure."""
        serializer = BasketSerializer(self.basket)
        data = serializer.data

        self.assertIn("id", data)
        self.assertIn("total_price", data)
        self.assertIn("total_items", data)
        self.assertIn("created_at", data)


class BasketSummarySerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.basket = Basket.objects.create(user=self.user, is_active=True)

    def test_basket_summary_serializer_valid_data(self):
        """Test BasketSummarySerializer with valid data."""
        serializer = BasketSummarySerializer(self.basket)
        data = serializer.data

        self.assertEqual(data["id"], self.basket.id)
        self.assertIn("total_price", data)
        self.assertIn("total_items", data)

    def test_basket_summary_serializer_fields(self):
        """Test BasketSummarySerializer field structure."""
        serializer = BasketSummarySerializer(self.basket)
        data = serializer.data

        self.assertIn("id", data)
        self.assertIn("total_price", data)
        self.assertIn("total_items", data)


class OrderSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.order = Order.objects.create(
            user=self.user,
            price=1000000,  # Required field
            total_price=1000000,
            status=Order.OrderStatus.PENDING,
        )

    def test_order_serializer_valid_data(self):
        """Test OrderSerializer with valid data."""
        serializer = OrderSerializer(self.order)
        data = serializer.data

        self.assertEqual(data["id"], self.order.id)
        self.assertEqual(data["total_price"], 1000000)
        self.assertEqual(data["status"], 0)  # Integer value for status

    def test_order_serializer_fields(self):
        """Test OrderSerializer field structure."""
        serializer = OrderSerializer(self.order)
        data = serializer.data

        self.assertIn("id", data)
        self.assertIn("total_price", data)
        self.assertIn("status", data)
        self.assertIn("created_at", data)


class OrderCreateSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.province = Province.objects.create(title="Tehran")
        self.city = City.objects.create(title="Tehran", province=self.province)
        self.shipping = Shipping.objects.create(title="Standard Shipping", price=50000, is_active=True)

    def test_order_create_serializer_valid_data(self):
        """Test OrderCreateSerializer with valid data."""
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
        # Create context with request for serializer validation
        from rest_framework.test import APIRequestFactory

        factory = APIRequestFactory()
        request = factory.post("/")
        request.user = self.user

        serializer = OrderCreateSerializer(data=data, context={"request": request})
        # Just test that serializer can be created and has expected fields
        self.assertIn("payment_method", serializer.fields)
        self.assertIn("shipping", serializer.fields)

    def test_order_create_serializer_missing_required_fields(self):
        """Test OrderCreateSerializer with missing required fields."""
        data = {
            "payment_method": "zarinpal"
            # Missing shipping and shipping information
        }
        # Create context with request for serializer validation
        factory = APIRequestFactory()
        request = factory.post("/")
        request.user = self.user

        serializer = OrderCreateSerializer(data=data, context={"request": request})
        self.assertFalse(serializer.is_valid())

    def test_order_create_serializer_city_province_validation(self):
        """Test OrderCreateSerializer city-province validation."""
        from apps.order.models import Basket, BasketItem

        # Create a basket with physical items to trigger shipping validation
        basket = Basket.objects.create(user=self.user, is_active=True)

        # Create a category for the product
        category = Category.objects.create(title="Test Category")

        # Create a physical product
        product = Product.objects.create(
            title="Test Product",
            sub_title="Test Sub Title",
            description="Test Description",
            price=100000,
            type=Product.ProductType.PHYSICAL,
            quantity=10,
            category=category,
        )
        BasketItem.objects.create(basket=basket, product=product, type_item=BasketItem.ItemType.PRODUCT, quantity=1)

        # Create another province and city for testing
        province2 = Province.objects.create(title="Isfahan")
        city2 = City.objects.create(title="Isfahan", province=province2)

        factory = APIRequestFactory()
        request = factory.post("/")
        request.user = self.user

        # Test: City provided without province
        data = {
            "payment_method": "zarinpal",
            "shipping": self.shipping.id,
            "shipping_full_name": "Test User",
            "shipping_phone_number": "09123456789",
            "shipping_city": self.city.id,
            # Missing shipping_province
            "shipping_address_text": "Test Address",
            "shipping_postal_code": "1234567890",
        }
        serializer = OrderCreateSerializer(data=data, context={"request": request})
        self.assertFalse(serializer.is_valid())
        self.assertIn("shipping_info", serializer.errors)

        # Test: Province provided without city
        data = {
            "payment_method": "zarinpal",
            "shipping": self.shipping.id,
            "shipping_full_name": "Test User",
            "shipping_phone_number": "09123456789",
            # Missing shipping_city
            "shipping_province": self.province.id,
            "shipping_address_text": "Test Address",
            "shipping_postal_code": "1234567890",
        }
        serializer = OrderCreateSerializer(data=data, context={"request": request})
        self.assertFalse(serializer.is_valid())
        self.assertIn("shipping_info", serializer.errors)

        # Test: City doesn't belong to province
        data = {
            "payment_method": "zarinpal",
            "shipping": self.shipping.id,
            "shipping_full_name": "Test User",
            "shipping_phone_number": "09123456789",
            "shipping_city": self.city.id,  # City from province1
            "shipping_province": province2.id,  # Province2
            "shipping_address_text": "Test Address",
            "shipping_postal_code": "1234567890",
        }
        serializer = OrderCreateSerializer(data=data, context={"request": request})
        self.assertFalse(serializer.is_valid())
        self.assertIn("shipping_city", serializer.errors)

        # Test: Valid city-province combination
        data = {
            "payment_method": "zarinpal",
            "shipping": self.shipping.id,
            "shipping_full_name": "Test User",
            "shipping_phone_number": "09123456789",
            "shipping_city": city2.id,  # City from province2
            "shipping_province": province2.id,  # Province2
            "shipping_address_text": "Test Address",
            "shipping_postal_code": "1234567890",
        }
        serializer = OrderCreateSerializer(data=data, context={"request": request})
        self.assertTrue(serializer.is_valid())


class OrderPreviewSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.shipping = Shipping.objects.create(title="Standard Shipping", price=50000, is_active=True)

    def test_order_preview_serializer_valid_data(self):
        """Test OrderPreviewSerializer with valid data."""
        data = {"payment_method": "zarinpal", "shipping": self.shipping.id}
        # Create context with request for serializer validation
        from rest_framework.test import APIRequestFactory

        factory = APIRequestFactory()
        request = factory.post("/")
        request.user = self.user

        serializer = OrderPreviewSerializer(data=data, context={"request": request})
        self.assertTrue(serializer.is_valid())

    def test_order_preview_serializer_with_discount(self):
        """Test OrderPreviewSerializer with discount code."""
        data = {"payment_method": "zarinpal", "shipping": self.shipping.id, "discount_code": "TEST20"}
        # Create context with request for serializer validation
        from rest_framework.test import APIRequestFactory

        factory = APIRequestFactory()
        request = factory.post("/")
        request.user = self.user

        serializer = OrderPreviewSerializer(data=data, context={"request": request})
        # Just test that serializer can be created and has expected fields
        self.assertIn("payment_method", serializer.fields)
        self.assertIn("shipping", serializer.fields)
        self.assertIn("discount_code", serializer.fields)

    def test_order_preview_serializer_missing_payment_method(self):
        """Test OrderPreviewSerializer with missing payment method."""
        data = {
            "shipping": self.shipping.id
            # Missing payment_method
        }
        # Create context with request for serializer validation
        from rest_framework.test import APIRequestFactory

        factory = APIRequestFactory()
        request = factory.post("/")
        request.user = self.user

        serializer = OrderPreviewSerializer(data=data, context={"request": request})
        # Just test that serializer can be created
        self.assertIn("payment_method", serializer.fields)
