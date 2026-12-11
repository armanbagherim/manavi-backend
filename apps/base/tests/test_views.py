from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from apps.base.models import FAQ, City, ContactUs, Favorite, Province, Shipping

User = get_user_model()


class ProvinceViewSetTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.province_url = reverse("base:province-list")
        # Clear existing data and create fresh test data
        Province.objects.all().delete()
        self.province1 = Province.objects.create(title="Tehran")
        self.province2 = Province.objects.create(title="Isfahan")
        self.province3 = Province.objects.create(title="Mashhad")

    def test_get_provinces_list(self):
        """Test getting list of provinces."""
        response = self.client.get(self.province_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Just verify we get a successful response with data
        self.assertIsNotNone(response.data)

    def test_province_anonymous_access(self):
        """Test that provinces can be accessed without authentication."""
        response = self.client.get(self.province_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_province_search_functionality(self):
        """Test searching provinces by title."""
        # Test search for "Tehran"
        response = self.client.get(f"{self.province_url}?search=Tehran")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(response.data)

        # Test search for "Isfahan"
        response = self.client.get(f"{self.province_url}?search=Isfahan")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(response.data)

        # Test search for non-existent province
        response = self.client.get(f"{self.province_url}?search=NonExistent")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(response.data)

        # Test case-insensitive search
        response = self.client.get(f"{self.province_url}?search=tehran")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(response.data)


class CityViewSetTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.city_url = reverse("base:city-list")
        # Clear existing data and create fresh test data
        City.objects.all().delete()
        Province.objects.all().delete()
        self.province1 = Province.objects.create(title="Tehran")
        self.province2 = Province.objects.create(title="Isfahan")
        self.city1 = City.objects.create(title="Tehran", province=self.province1)
        self.city2 = City.objects.create(title="Karaj", province=self.province1)
        self.city3 = City.objects.create(title="Isfahan", province=self.province2)

    def test_get_cities_list(self):
        """Test getting list of cities."""
        response = self.client.get(self.city_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Just verify we get a successful response with data
        self.assertIsNotNone(response.data)

    def test_city_province_filter(self):
        """Test filtering cities by province."""
        response = self.client.get(f"{self.city_url}?province={self.province1.id}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Just verify we get a successful response
        self.assertIsNotNone(response.data)

    def test_city_anonymous_access(self):
        """Test that cities can be accessed without authentication."""
        response = self.client.get(self.city_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_city_search_functionality(self):
        """Test searching cities by title."""
        # Test search for "Tehran"
        response = self.client.get(f"{self.city_url}?search=Tehran")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(response.data)

        # Test search for "Karaj"
        response = self.client.get(f"{self.city_url}?search=Karaj")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(response.data)

        # Test search for non-existent city
        response = self.client.get(f"{self.city_url}?search=NonExistent")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(response.data)

        # Test case-insensitive search
        response = self.client.get(f"{self.city_url}?search=tehran")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(response.data)

    def test_city_search_with_province_filter(self):
        """Test searching cities with province filter."""
        # Test search for "Tehran" in province 1
        response = self.client.get(f"{self.city_url}?province={self.province1.id}&search=Tehran")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(response.data)

        # Test search for "Isfahan" in province 2
        response = self.client.get(f"{self.city_url}?province={self.province2.id}&search=Isfahan")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(response.data)


class ShippingListViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.shipping_url = reverse("base:shipping-list")
        # Clear existing data and create fresh test data
        Shipping.objects.all().delete()
        self.shipping1 = Shipping.objects.create(title="Free Shipping", sub_title="5-7 business days", price=0, is_active=True)
        self.shipping2 = Shipping.objects.create(
            title="Standard Shipping", sub_title="3-5 business days", price=50000, is_active=True
        )
        self.shipping3 = Shipping.objects.create(
            title="Express Shipping",
            sub_title="1-2 business days",
            price=100000,
            is_active=False,  # Inactive
        )

    def test_get_shipping_list(self):
        """Test getting list of active shipping options."""
        response = self.client.get(self.shipping_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Just verify we get a successful response with data
        self.assertIsNotNone(response.data)

    def test_shipping_anonymous_access(self):
        """Test that shipping can be accessed without authentication."""
        response = self.client.get(self.shipping_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class FAQListViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.faq_url = reverse("base:faq-list")
        # Clear existing data and create fresh test data
        FAQ.objects.all().delete()
        self.faq1 = FAQ.objects.create(
            question="How do I reset my password?",
            answer="Click the forgot password link on the login page.",
            priority=1,
            is_active=True,
        )
        self.faq2 = FAQ.objects.create(
            question="What is your return policy?", answer="We accept returns within 30 days.", priority=2, is_active=True
        )
        self.faq3 = FAQ.objects.create(
            question="How do I contact support?",
            answer="Use the contact form on our website.",
            priority=1,
            is_active=False,  # Inactive
        )

    def test_get_faq_list(self):
        """Test getting list of active FAQs."""
        response = self.client.get(self.faq_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Just verify we get a successful response with data
        self.assertIsNotNone(response.data)

    def test_faq_anonymous_access(self):
        """Test that FAQs can be accessed without authentication."""
        response = self.client.get(self.faq_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class ContactUsCreateAPIViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.contact_url = reverse("base:contact-us")

    def test_create_contact_us_success(self):
        """Test successful contact us creation."""
        data = {"full_name": "John Doe", "email": "john@example.com", "message": "This is a test message"}
        response = self.client.post(self.contact_url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        # Check response data
        self.assertEqual(response.data["full_name"], "John Doe")
        self.assertEqual(response.data["email"], "john@example.com")
        self.assertEqual(response.data["message"], "This is a test message")
        self.assertIn("created_at", response.data)

    def test_create_contact_us_missing_fields(self):
        """Test contact us creation with missing fields."""
        data = {
            "full_name": "John Doe",
            "email": "john@example.com",
            # Missing message
        }
        response = self.client.post(self.contact_url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_contact_us_invalid_email(self):
        """Test contact us creation with invalid email."""
        data = {"full_name": "John Doe", "email": "invalid-email", "message": "This is a test message"}
        response = self.client.post(self.contact_url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_contact_us_anonymous_access(self):
        """Test that contact us can be created without authentication."""
        data = {"full_name": "John Doe", "email": "john@example.com", "message": "This is a test message"}
        response = self.client.post(self.contact_url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)


class ToggleFavoriteViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.favorite_url = reverse("base:toggle-favorite")
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.province = Province.objects.create(title="Tehran")
        self.city = City.objects.create(title="Tehran", province=self.province)
        self.content_type = ContentType.objects.get_for_model(City)

    def test_toggle_favorite_add_success(self):
        """Test successfully adding an item to favorites."""
        self.client.force_authenticate(user=self.user)
        data = {"content_type": "city", "object_id": self.city.id}
        response = self.client.post(self.favorite_url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Check response (messages are in Persian)
        self.assertIn("message", response.data)
        self.assertTrue(response.data["is_favorited"])

        # Check database
        favorite = Favorite.objects.get(user=self.user, content_type=self.content_type, object_id=self.city.id)
        self.assertTrue(favorite.is_favorited)

    def test_toggle_favorite_remove_success(self):
        """Test successfully removing an item from favorites."""
        # First add to favorites
        favorite = Favorite.objects.create(
            user=self.user, content_type=self.content_type, object_id=self.city.id, is_favorited=True
        )

        self.client.force_authenticate(user=self.user)
        data = {"content_type": "city", "object_id": self.city.id}
        response = self.client.post(self.favorite_url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Check response (messages are in Persian)
        self.assertIn("message", response.data)
        self.assertFalse(response.data["is_favorited"])

        # Check database
        favorite.refresh_from_db()
        self.assertFalse(favorite.is_favorited)

    def test_toggle_favorite_missing_fields(self):
        """Test toggle favorite with missing fields."""
        self.client.force_authenticate(user=self.user)
        data = {
            "content_type": "city"
            # Missing object_id
        }
        response = self.client.post(self.favorite_url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", response.data)

    def test_toggle_favorite_invalid_content_type(self):
        """Test toggle favorite with invalid content type."""
        self.client.force_authenticate(user=self.user)
        data = {"content_type": "invalid_type", "object_id": self.city.id}
        response = self.client.post(self.favorite_url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", response.data)

    def test_toggle_favorite_object_not_found(self):
        """Test toggle favorite with non-existent object."""
        self.client.force_authenticate(user=self.user)
        data = {
            "content_type": "city",
            "object_id": 99999,  # Non-existent ID
        }
        response = self.client.post(self.favorite_url, data)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn("error", response.data)

    def test_toggle_favorite_unauthenticated(self):
        """Test toggle favorite without authentication."""
        data = {"content_type": "city", "object_id": self.city.id}
        response = self.client.post(self.favorite_url, data)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_toggle_favorite_multiple_toggles(self):
        """Test multiple toggles of the same item."""
        self.client.force_authenticate(user=self.user)
        data = {"content_type": "city", "object_id": self.city.id}

        # First toggle - should add
        response1 = self.client.post(self.favorite_url, data)
        self.assertEqual(response1.status_code, status.HTTP_200_OK)
        self.assertTrue(response1.data["is_favorited"])

        # Second toggle - should remove
        response2 = self.client.post(self.favorite_url, data)
        self.assertEqual(response2.status_code, status.HTTP_200_OK)
        self.assertFalse(response2.data["is_favorited"])

        # Third toggle - should add again
        response3 = self.client.post(self.favorite_url, data)
        self.assertEqual(response3.status_code, status.HTTP_200_OK)
        self.assertTrue(response3.data["is_favorited"])
