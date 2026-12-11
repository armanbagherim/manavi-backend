from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APITestCase

from apps.shop.models import Category, Product, ProductDiscount
from apps.shop.serializers import (
    CategorySerializer,
    ProductDetailSerializer,
    ProductListSerializer,
)

User = get_user_model()


class CategorySerializerTest(TestCase):
    def setUp(self):
        self.category = Category.objects.create(title="Electronics", slug="electronics", is_active=True)

    def test_category_serializer_valid_data(self):
        """Test CategorySerializer with valid data."""
        serializer = CategorySerializer(self.category)
        data = serializer.data

        self.assertEqual(data["id"], self.category.id)
        self.assertEqual(data["title"], "Electronics")
        self.assertEqual(data["slug"], "electronics")
        self.assertTrue(data["is_active"])
        self.assertIn("products_count", data)

    def test_category_serializer_fields(self):
        """Test CategorySerializer field structure."""
        serializer = CategorySerializer(self.category)
        data = serializer.data

        self.assertIn("id", data)
        self.assertIn("title", data)
        self.assertIn("slug", data)
        self.assertIn("is_active", data)
        self.assertIn("products_count", data)
        self.assertIsInstance(data["id"], int)
        self.assertIsInstance(data["title"], str)
        self.assertIsInstance(data["slug"], str)
        self.assertIsInstance(data["is_active"], bool)
        self.assertIsInstance(data["products_count"], int)

    def test_category_serializer_readonly_fields(self):
        """Test CategorySerializer readonly fields."""
        serializer = CategorySerializer(self.category)
        data = serializer.data

        # These fields should be read-only
        self.assertIn("id", data)
        self.assertIn("products_count", data)

    def test_category_serializer_products_count(self):
        """Test CategorySerializer products_count method."""
        # Create a product to test products_count
        product = Product.objects.create(
            title="iPhone 15",
            sub_title="Latest iPhone model",
            description="The newest iPhone with advanced features",
            category=self.category,
            type=Product.ProductType.PHYSICAL,
            price=1000,
            quantity=50,
            slug="iphone-15",
            is_active=True,
        )

        serializer = CategorySerializer(self.category)
        data = serializer.data

        # Should return count of active products in this category
        self.assertEqual(data["products_count"], 1)


class ProductListSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Electronics", slug="electronics", is_active=True)
        self.product = Product.objects.create(
            title="iPhone 15",
            sub_title="Latest iPhone model",
            description="The newest iPhone with advanced features",
            category=self.category,
            type=Product.ProductType.PHYSICAL,
            price=1000,
            quantity=50,
            slug="iphone-15",
            is_active=True,
        )

    def test_product_list_serializer_valid_data(self):
        """Test ProductListSerializer with valid data."""
        serializer = ProductListSerializer(self.product)
        data = serializer.data

        self.assertEqual(data["id"], self.product.id)
        self.assertEqual(data["title"], "iPhone 15")
        self.assertEqual(data["sub_title"], "Latest iPhone model")
        self.assertEqual(data["price"], 1000)
        self.assertEqual(data["quantity"], 50)
        self.assertEqual(data["slug"], "iphone-15")
        self.assertEqual(data["type"], "physical")
        self.assertIn("is_favorite", data)

    def test_product_list_serializer_fields(self):
        """Test ProductListSerializer field structure."""
        serializer = ProductListSerializer(self.product)
        data = serializer.data

        self.assertIn("id", data)
        self.assertIn("title", data)
        self.assertIn("sub_title", data)
        self.assertIn("slug", data)
        self.assertIn("image_url", data)
        self.assertIn("price", data)
        self.assertIn("quantity", data)
        self.assertIn("type", data)
        self.assertIn("final_price", data)
        self.assertIn("has_discount", data)
        self.assertIn("has_access", data)
        self.assertIn("is_in_basket", data)
        self.assertIn("quantity_in_basket", data)
        self.assertIn("has_bought", data)
        self.assertIn("is_favorite", data)
        self.assertIsInstance(data["id"], int)
        self.assertIsInstance(data["title"], str)
        self.assertIsInstance(data["sub_title"], str)
        self.assertIsInstance(data["price"], int)
        self.assertIsInstance(data["quantity"], int)
        self.assertIsInstance(data["type"], str)

    def test_product_list_serializer_is_favorite_unauthenticated(self):
        """Test ProductListSerializer is_favorite for unauthenticated user."""
        serializer = ProductListSerializer(self.product)
        data = serializer.data

        # Should be None for unauthenticated users
        self.assertIsNone(data["is_favorite"])


class ProductDetailSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Electronics", slug="electronics", is_active=True)
        self.product = Product.objects.create(
            title="iPhone 15",
            sub_title="Latest iPhone model",
            description="The newest iPhone with advanced features",
            category=self.category,
            type=Product.ProductType.PHYSICAL,
            price=1000,
            quantity=50,
            slug="iphone-15",
            is_active=True,
        )

    def test_product_detail_serializer_valid_data(self):
        """Test ProductDetailSerializer with valid data."""
        serializer = ProductDetailSerializer(self.product)
        data = serializer.data

        self.assertEqual(data["id"], self.product.id)
        self.assertEqual(data["title"], "iPhone 15")
        self.assertEqual(data["sub_title"], "Latest iPhone model")
        self.assertEqual(data["description"], "The newest iPhone with advanced features")
        self.assertEqual(data["price"], 1000)
        self.assertEqual(data["quantity"], 50)
        self.assertEqual(data["slug"], "iphone-15")
        self.assertEqual(data["type"], "physical")
        self.assertIn("category", data)
        self.assertIn("is_favorite", data)

    def test_product_detail_serializer_fields(self):
        """Test ProductDetailSerializer field structure."""
        serializer = ProductDetailSerializer(self.product)
        data = serializer.data

        self.assertIn("id", data)
        self.assertIn("title", data)
        self.assertIn("sub_title", data)
        self.assertIn("description", data)
        self.assertIn("rich_content", data)
        self.assertIn("image_url", data)
        self.assertIn("price", data)
        self.assertIn("quantity", data)
        self.assertIn("slug", data)
        self.assertIn("type", data)
        self.assertIn("category", data)
        self.assertIn("download_file", data)
        self.assertIn("final_price", data)
        self.assertIn("has_discount", data)
        self.assertIn("has_access", data)
        self.assertIn("is_in_basket", data)
        self.assertIn("quantity_in_basket", data)
        self.assertIn("has_bought", data)
        self.assertIn("is_favorite", data)
        self.assertIsInstance(data["id"], int)
        self.assertIsInstance(data["title"], str)
        self.assertIsInstance(data["sub_title"], str)
        self.assertIsInstance(data["description"], str)
        self.assertIsInstance(data["price"], int)
        self.assertIsInstance(data["quantity"], int)
        self.assertIsInstance(data["type"], str)

    def test_product_detail_serializer_category_data(self):
        """Test ProductDetailSerializer category data."""
        serializer = ProductDetailSerializer(self.product)
        data = serializer.data

        self.assertIn("category", data)
        # Category should be serialized as a string (StringRelatedField)
        self.assertEqual(data["category"], "Electronics")

    def test_product_detail_serializer_is_favorite_unauthenticated(self):
        """Test ProductDetailSerializer is_favorite for unauthenticated user."""
        serializer = ProductDetailSerializer(self.product)
        data = serializer.data

        # Should be None for unauthenticated users
        self.assertIsNone(data["is_favorite"])
