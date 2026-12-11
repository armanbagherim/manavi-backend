from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from django.utils import timezone

from apps.base.models import FAQ, City, ContactUs, Favorite, Province, Shipping

User = get_user_model()


class ProvinceModelTest(TestCase):
    def setUp(self):
        self.province = Province.objects.create(title="Tehran")

    def test_province_creation(self):
        """Test province creation."""
        self.assertEqual(self.province.title, "Tehran")
        self.assertIsNotNone(self.province.created_at)

    def test_province_str_representation(self):
        """Test province string representation."""
        self.assertEqual(str(self.province), "Tehran")

    def test_province_ordering(self):
        """Test province ordering by title."""
        Province.objects.create(title="Isfahan")
        Province.objects.create(title="Mashhad")

        provinces = Province.objects.all()
        self.assertEqual(provinces[0].title, "Isfahan")
        self.assertEqual(provinces[1].title, "Mashhad")
        self.assertEqual(provinces[2].title, "Tehran")


class CityModelTest(TestCase):
    def setUp(self):
        self.province = Province.objects.create(title="Tehran")
        self.city = City.objects.create(title="Tehran", province=self.province)

    def test_city_creation(self):
        """Test city creation."""
        self.assertEqual(self.city.title, "Tehran")
        self.assertEqual(self.city.province, self.province)
        self.assertIsNotNone(self.city.created_at)

    def test_city_str_representation(self):
        """Test city string representation."""
        self.assertEqual(str(self.city), "Tehran - Tehran")

    def test_city_ordering(self):
        """Test city ordering by province and title."""
        isfahan_province = Province.objects.create(title="Isfahan")
        City.objects.create(title="Isfahan", province=isfahan_province)
        City.objects.create(title="Karaj", province=self.province)

        cities = City.objects.all()
        self.assertEqual(cities[0].title, "Isfahan")  # Isfahan province first
        self.assertEqual(cities[1].title, "Karaj")  # Then Tehran province cities
        self.assertEqual(cities[2].title, "Tehran")


class ShippingModelTest(TestCase):
    def setUp(self):
        self.shipping = Shipping.objects.create(
            title="Standard Shipping", sub_title="3-5 business days", price=50000, is_active=True
        )

    def test_shipping_creation(self):
        """Test shipping creation."""
        self.assertEqual(self.shipping.title, "Standard Shipping")
        self.assertEqual(self.shipping.sub_title, "3-5 business days")
        self.assertEqual(self.shipping.price, 50000)
        self.assertTrue(self.shipping.is_active)
        self.assertIsNotNone(self.shipping.created_at)

    def test_shipping_str_representation(self):
        """Test shipping string representation."""
        self.assertEqual(str(self.shipping), "Standard Shipping - 50000 تومان")

    def test_shipping_ordering(self):
        """Test shipping ordering by price and title."""
        Shipping.objects.create(title="Express Shipping", price=100000, is_active=True)
        Shipping.objects.create(title="Free Shipping", price=0, is_active=True)

        shipping_options = Shipping.objects.all()
        self.assertEqual(shipping_options[0].title, "Free Shipping")  # Price 0
        self.assertEqual(shipping_options[1].title, "Standard Shipping")  # Price 50000
        self.assertEqual(shipping_options[2].title, "Express Shipping")  # Price 100000


class FAQModelTest(TestCase):
    def setUp(self):
        self.faq = FAQ.objects.create(
            question="How do I reset my password?",
            answer="You can reset your password by clicking the forgot password link.",
            priority=1,
            is_active=True,
        )

    def test_faq_creation(self):
        """Test FAQ creation."""
        self.assertEqual(self.faq.question, "How do I reset my password?")
        self.assertEqual(self.faq.answer, "You can reset your password by clicking the forgot password link.")
        self.assertEqual(self.faq.priority, 1)
        self.assertTrue(self.faq.is_active)
        self.assertIsNotNone(self.faq.created_at)

    def test_faq_str_representation(self):
        """Test FAQ string representation."""
        self.assertEqual(str(self.faq), "How do I reset my password?...")

    def test_faq_ordering(self):
        """Test FAQ ordering by priority and creation date."""
        FAQ.objects.create(
            question="What is your return policy?", answer="We accept returns within 30 days.", priority=2, is_active=True
        )
        FAQ.objects.create(
            question="How do I contact support?",
            answer="You can contact us through the contact form.",
            priority=1,
            is_active=True,
        )

        faqs = FAQ.objects.all()
        # Higher priority first, then by creation date (newer first)
        self.assertEqual(faqs[0].priority, 2)  # Higher priority first
        self.assertEqual(faqs[1].priority, 1)  # Lower priority
        self.assertEqual(faqs[2].priority, 1)  # Same priority, newer first


class ContactUsModelTest(TestCase):
    def setUp(self):
        self.contact = ContactUs.objects.create(
            full_name="John Doe", email="john@example.com", message="This is a test message"
        )

    def test_contact_us_creation(self):
        """Test ContactUs creation."""
        self.assertEqual(self.contact.full_name, "John Doe")
        self.assertEqual(self.contact.email, "john@example.com")
        self.assertEqual(self.contact.message, "This is a test message")
        self.assertIsNone(self.contact.response)
        self.assertIsNone(self.contact.responded_by)
        self.assertIsNotNone(self.contact.created_at)

    def test_contact_us_str_representation(self):
        """Test ContactUs string representation."""
        self.assertEqual(str(self.contact), "John Doe <john@example.com>")

    def test_contact_us_with_response(self):
        """Test ContactUs with response."""
        user = User.objects.create(username="admin_test", email="admin_test@example.com")
        self.contact.response = "Thank you for your message. We will get back to you soon."
        self.contact.responded_at = timezone.now()
        self.contact.responded_by = user
        self.contact.save()

        self.assertIsNotNone(self.contact.response)
        self.assertIsNotNone(self.contact.responded_at)
        self.assertEqual(self.contact.responded_by, user)


class FavoriteModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.province = Province.objects.create(title="Tehran")
        self.city = City.objects.create(title="Tehran", province=self.province)
        self.content_type = ContentType.objects.get_for_model(City)

        self.favorite = Favorite.objects.create(
            user=self.user, content_type=self.content_type, object_id=self.city.id, is_favorited=True
        )

    def test_favorite_creation(self):
        """Test Favorite creation."""
        self.assertEqual(self.favorite.user, self.user)
        self.assertEqual(self.favorite.content_type, self.content_type)
        self.assertEqual(self.favorite.object_id, self.city.id)
        self.assertTrue(self.favorite.is_favorited)
        self.assertIsNotNone(self.favorite.created_at)

    def test_favorite_str_representation(self):
        """Test Favorite string representation."""
        expected = f"Favorite - User: {self.user}, city: {self.city.id}"
        self.assertEqual(str(self.favorite), expected)

    def test_favorite_unique_constraint(self):
        """Test that users can't have duplicate favorites for the same object."""
        # Try to create another favorite for the same user and object
        with self.assertRaises(Exception):  # Should raise IntegrityError
            Favorite.objects.create(user=self.user, content_type=self.content_type, object_id=self.city.id, is_favorited=False)

    def test_favorite_content_object_access(self):
        """Test accessing the favorited object through content_object."""
        self.assertEqual(self.favorite.content_object, self.city)

    def test_favorite_ordering(self):
        """Test Favorite ordering by creation date (newest first)."""
        # Create another favorite
        province2 = Province.objects.create(title="Isfahan")
        city2 = City.objects.create(title="Isfahan", province=province2)
        favorite2 = Favorite.objects.create(
            user=self.user, content_type=self.content_type, object_id=city2.id, is_favorited=True
        )

        favorites = Favorite.objects.all()
        self.assertEqual(favorites[0], favorite2)  # Newer first
        self.assertEqual(favorites[1], self.favorite)  # Older second

    def test_favorite_get_or_create(self):
        """Test Favorite get_or_create functionality."""
        # This should return the existing favorite, not create a new one
        favorite, created = Favorite.objects.get_or_create(
            user=self.user, content_type=self.content_type, object_id=self.city.id, defaults={"is_favorited": False}
        )

        self.assertFalse(created)  # Should not create new
        self.assertEqual(favorite, self.favorite)  # Should return existing
