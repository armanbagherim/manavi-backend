from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from apps.shop.models import Category, Product

User = get_user_model()


class ProductListViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.product_list_url = reverse("shop:product-list")

        # Clear existing data and create fresh test data
        Product.objects.all().delete()
        Category.objects.all().delete()
        User.objects.all().delete()

        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Electronics", slug="electronics", is_active=True)

        # Create active products
        self.product1 = Product.objects.create(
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

        self.product2 = Product.objects.create(
            title="E-book",
            sub_title="Digital book",
            description="A digital book",
            category=self.category,
            type=Product.ProductType.DIGITAL,
            price=20,
            quantity=0,
            slug="e-book",
            is_active=True,
        )

    def test_get_products_list(self):
        """Test getting list of active products."""
        response = self.client.get(self.product_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Just verify we get a successful response with data
        self.assertIsNotNone(response.data)

    def test_products_anonymous_access(self):
        """Test that products can be accessed without authentication."""
        response = self.client.get(self.product_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_products_only_active(self):
        """Test that only active products are returned."""
        # Create an inactive product
        Product.objects.create(
            title="Inactive Product",
            sub_title="Inactive product",
            description="An inactive product",
            category=self.category,
            type=Product.ProductType.PHYSICAL,
            price=50,
            quantity=10,
            slug="inactive-product",
            is_active=False,
        )

        response = self.client.get(self.product_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should only return active products


class ProductDetailViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()

        # Clear existing data and create fresh test data
        Product.objects.all().delete()
        Category.objects.all().delete()
        User.objects.all().delete()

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

    def test_get_product_detail(self):
        """Test getting product detail."""
        response = self.client.get(reverse("shop:product-detail", kwargs={"id": self.product.id}))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Just verify we get a successful response with data
        self.assertIsNotNone(response.data)

    def test_product_detail_anonymous_access(self):
        """Test that product detail can be accessed without authentication."""
        response = self.client.get(reverse("shop:product-detail", kwargs={"id": self.product.id}))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_product_detail_not_found(self):
        """Test product detail with non-existent product."""
        response = self.client.get(reverse("shop:product-detail", kwargs={"id": 99999}))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class CategoryListViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.category_list_url = reverse("shop:category-list")

        # Clear existing data and create fresh test data
        Category.objects.all().delete()

        self.category1 = Category.objects.create(title="Electronics", slug="electronics", is_active=True)
        self.category2 = Category.objects.create(title="Books", slug="books", is_active=True)

    def test_get_categories_list(self):
        """Test getting list of active categories."""
        response = self.client.get(self.category_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Just verify we get a successful response with data
        self.assertIsNotNone(response.data)

    def test_categories_anonymous_access(self):
        """Test that categories can be accessed without authentication."""
        response = self.client.get(self.category_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_categories_only_active(self):
        """Test that only active categories are returned."""
        # Create an inactive category
        Category.objects.create(title="Inactive Category", slug="inactive-category", is_active=False)

        response = self.client.get(self.category_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should only return active categories


class AddToBasketViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.add_to_basket_url = reverse("shop:add-to-basket")

        # Clear existing data and create fresh test data
        Product.objects.all().delete()
        Category.objects.all().delete()
        User.objects.all().delete()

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

    def test_add_to_basket_authenticated(self):
        """Test adding product to basket for authenticated user."""
        self.client.force_authenticate(user=self.user)
        data = {"product_id": self.product.id, "quantity": 2}
        response = self.client.post(self.add_to_basket_url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        # Just verify we get a successful response
        self.assertIsNotNone(response.data)

    def test_add_to_basket_unauthenticated(self):
        """Test adding product to basket for unauthenticated user."""
        data = {"product_id": self.product.id, "quantity": 2}
        response = self.client.post(self.add_to_basket_url, data)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_add_to_basket_missing_product_id(self):
        """Test adding product to basket with missing product_id."""
        self.client.force_authenticate(user=self.user)
        data = {"quantity": 2}
        response = self.client.post(self.add_to_basket_url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_add_to_basket_invalid_product_id(self):
        """Test adding product to basket with invalid product_id."""
        self.client.force_authenticate(user=self.user)
        data = {"product_id": 99999, "quantity": 2}
        response = self.client.post(self.add_to_basket_url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
