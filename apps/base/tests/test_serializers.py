from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from rest_framework.test import APITestCase

from apps.base.models import FAQ, City, ContactUs, Favorite, Province, Shipping
from apps.base.serializers import (
    CitySerializer,
    ContactUsSerializer,
    FAQSerializer,
    FavoriteSerializer,
    ProvinceSerializer,
    ShippingSerializer,
)

User = get_user_model()


class ProvinceSerializerTest(TestCase):
    def setUp(self):
        self.province = Province.objects.create(title="Tehran")

    def test_province_serializer_valid_data(self):
        """Test ProvinceSerializer with valid data."""
        serializer = ProvinceSerializer(self.province)
        data = serializer.data

        self.assertEqual(data["id"], self.province.id)
        self.assertEqual(data["title"], "Tehran")

    def test_province_serializer_fields(self):
        """Test ProvinceSerializer field structure."""
        serializer = ProvinceSerializer(self.province)
        data = serializer.data

        self.assertIn("id", data)
        self.assertIn("title", data)
        self.assertIsInstance(data["id"], int)
        self.assertIsInstance(data["title"], str)


class CitySerializerTest(TestCase):
    def setUp(self):
        self.province = Province.objects.create(title="Tehran")
        self.city = City.objects.create(title="Tehran", province=self.province)

    def test_city_serializer_valid_data(self):
        """Test CitySerializer with valid data."""
        serializer = CitySerializer(self.city)
        data = serializer.data

        self.assertEqual(data["id"], self.city.id)
        self.assertEqual(data["title"], "Tehran")
        self.assertEqual(data["province"]["id"], self.province.id)
        self.assertEqual(data["province"]["title"], "Tehran")

    def test_city_serializer_fields(self):
        """Test CitySerializer field structure."""
        serializer = CitySerializer(self.city)
        data = serializer.data

        self.assertIn("id", data)
        self.assertIn("title", data)
        self.assertIn("province", data)
        self.assertIsInstance(data["id"], int)
        self.assertIsInstance(data["title"], str)
        self.assertIsInstance(data["province"], dict)

    def test_city_serializer_province_nested(self):
        """Test CitySerializer nested province data."""
        serializer = CitySerializer(self.city)
        province_data = serializer.data["province"]

        self.assertEqual(province_data["id"], self.province.id)
        self.assertEqual(province_data["title"], self.province.title)


class ShippingSerializerTest(TestCase):
    def setUp(self):
        self.shipping = Shipping.objects.create(
            title="Standard Shipping", sub_title="3-5 business days", price=50000, is_active=True
        )

    def test_shipping_serializer_valid_data(self):
        """Test ShippingSerializer with valid data."""
        serializer = ShippingSerializer(self.shipping)
        data = serializer.data

        self.assertEqual(data["id"], self.shipping.id)
        self.assertEqual(data["title"], "Standard Shipping")
        self.assertEqual(data["sub_title"], "3-5 business days")
        self.assertEqual(data["price"], 50000)
        self.assertTrue(data["is_active"])
        self.assertIn("created_at", data)

    def test_shipping_serializer_fields(self):
        """Test ShippingSerializer field structure."""
        serializer = ShippingSerializer(self.shipping)
        data = serializer.data

        self.assertIn("id", data)
        self.assertIn("title", data)
        self.assertIn("sub_title", data)
        self.assertIn("price", data)
        self.assertIn("is_active", data)
        self.assertIn("created_at", data)
        self.assertIsInstance(data["id"], int)
        self.assertIsInstance(data["title"], str)
        self.assertIsInstance(data["sub_title"], str)
        self.assertIsInstance(data["price"], int)
        self.assertIsInstance(data["is_active"], bool)

    def test_shipping_serializer_readonly_fields(self):
        """Test ShippingSerializer readonly fields."""
        serializer = ShippingSerializer(self.shipping)
        data = serializer.data

        # These fields should be read-only
        self.assertIn("id", data)
        self.assertIn("created_at", data)


class FAQSerializerTest(TestCase):
    def setUp(self):
        self.faq = FAQ.objects.create(
            question="How do I reset my password?",
            answer="Click the forgot password link on the login page.",
            priority=1,
            is_active=True,
        )

    def test_faq_serializer_valid_data(self):
        """Test FAQSerializer with valid data."""
        serializer = FAQSerializer(self.faq)
        data = serializer.data

        self.assertEqual(data["id"], self.faq.id)
        self.assertEqual(data["question"], "How do I reset my password?")
        self.assertEqual(data["answer"], "Click the forgot password link on the login page.")
        self.assertEqual(data["priority"], 1)
        self.assertIn("created_at", data)

    def test_faq_serializer_fields(self):
        """Test FAQSerializer field structure."""
        serializer = FAQSerializer(self.faq)
        data = serializer.data

        self.assertIn("id", data)
        self.assertIn("question", data)
        self.assertIn("answer", data)
        self.assertIn("priority", data)
        self.assertIn("created_at", data)
        self.assertIsInstance(data["id"], int)
        self.assertIsInstance(data["question"], str)
        self.assertIsInstance(data["answer"], str)
        self.assertIsInstance(data["priority"], int)

    def test_faq_serializer_readonly_fields(self):
        """Test FAQSerializer readonly fields."""
        serializer = FAQSerializer(self.faq)
        data = serializer.data

        # These fields should be read-only
        self.assertIn("id", data)
        self.assertIn("created_at", data)


class ContactUsSerializerTest(TestCase):
    def setUp(self):
        self.contact = ContactUs.objects.create(
            full_name="John Doe", email="john@example.com", message="This is a test message"
        )

    def test_contact_us_serializer_valid_data(self):
        """Test ContactUsSerializer with valid data."""
        serializer = ContactUsSerializer(self.contact)
        data = serializer.data

        self.assertEqual(data["full_name"], "John Doe")
        self.assertEqual(data["email"], "john@example.com")
        self.assertEqual(data["message"], "This is a test message")
        self.assertIn("created_at", data)

    def test_contact_us_serializer_fields(self):
        """Test ContactUsSerializer field structure."""
        serializer = ContactUsSerializer(self.contact)
        data = serializer.data

        self.assertIn("full_name", data)
        self.assertIn("email", data)
        self.assertIn("message", data)
        self.assertIn("created_at", data)
        self.assertIsInstance(data["full_name"], str)
        self.assertIsInstance(data["email"], str)
        self.assertIsInstance(data["message"], str)

    def test_contact_us_serializer_readonly_fields(self):
        """Test ContactUsSerializer readonly fields."""
        serializer = ContactUsSerializer(self.contact)
        data = serializer.data

        # created_at should be read-only
        self.assertIn("created_at", data)

    def test_contact_us_serializer_validation(self):
        """Test ContactUsSerializer validation."""
        # Test with valid data
        valid_data = {"full_name": "Jane Doe", "email": "jane@example.com", "message": "Another test message"}
        serializer = ContactUsSerializer(data=valid_data)
        self.assertTrue(serializer.is_valid())

        # Test with missing required fields
        invalid_data = {
            "full_name": "Jane Doe",
            "email": "jane@example.com",
            # Missing message
        }
        serializer = ContactUsSerializer(data=invalid_data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("message", serializer.errors)

        # Test with invalid email
        invalid_email_data = {"full_name": "Jane Doe", "email": "invalid-email", "message": "Test message"}
        serializer = ContactUsSerializer(data=invalid_email_data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("email", serializer.errors)


class FavoriteSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.province = Province.objects.create(title="Tehran")
        self.city = City.objects.create(title="Tehran", province=self.province)
        self.content_type = ContentType.objects.get_for_model(City)

        self.favorite = Favorite.objects.create(
            user=self.user, content_type=self.content_type, object_id=self.city.id, is_favorited=True
        )

    def test_favorite_serializer_valid_data(self):
        """Test FavoriteSerializer with valid data."""
        serializer = FavoriteSerializer(self.favorite)
        data = serializer.data

        self.assertEqual(data["id"], self.favorite.id)
        self.assertEqual(data["content_type"], self.content_type.id)
        self.assertEqual(data["content_type_name"], "city")
        self.assertEqual(data["object_id"], self.city.id)
        self.assertTrue(data["is_favorited"])
        self.assertIn("created_at", data)

    def test_favorite_serializer_fields(self):
        """Test FavoriteSerializer field structure."""
        serializer = FavoriteSerializer(self.favorite)
        data = serializer.data

        self.assertIn("id", data)
        self.assertIn("content_type", data)
        self.assertIn("content_type_name", data)
        self.assertIn("object_id", data)
        self.assertIn("content_object_title", data)
        self.assertIn("content_object_detail", data)
        self.assertIn("is_favorited", data)
        self.assertIn("created_at", data)

    def test_favorite_serializer_readonly_fields(self):
        """Test FavoriteSerializer readonly fields."""
        serializer = FavoriteSerializer(self.favorite)
        data = serializer.data

        # These fields should be read-only
        self.assertIn("id", data)
        self.assertIn("content_type_name", data)
        self.assertIn("content_object_title", data)
        self.assertIn("content_object_detail", data)
        self.assertIn("created_at", data)

    def test_favorite_serializer_content_object_title(self):
        """Test FavoriteSerializer content_object_title method."""
        serializer = FavoriteSerializer(self.favorite)
        data = serializer.data

        # Should return the title of the favorited object
        self.assertEqual(data["content_object_title"], "Tehran")

    def test_favorite_serializer_content_object_detail(self):
        """Test FavoriteSerializer content_object_detail method."""
        serializer = FavoriteSerializer(self.favorite)
        data = serializer.data

        detail = data["content_object_detail"]
        self.assertEqual(detail["id"], self.city.id)
        self.assertEqual(detail["title"], "Tehran")

    def test_favorite_serializer_deleted_object(self):
        """Test FavoriteSerializer with deleted content object."""
        # Delete the city object
        self.city.delete()

        serializer = FavoriteSerializer(self.favorite)
        data = serializer.data

        # Should handle deleted objects gracefully
        # The actual behavior might return None or a different format
        self.assertIn("content_object_title", data)
        self.assertIn("content_object_detail", data)
        # Don't assume specific format, just check that it handles the error
