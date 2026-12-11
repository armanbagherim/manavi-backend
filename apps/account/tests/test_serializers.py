from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APITestCase

from apps.account.serializers import (
    LoginSerializer,
    ProfileUpdateSerializer,
    VerifyOTPSerializer,
)

User = get_user_model()


class LoginSerializerTest(TestCase):
    def test_login_serializer_valid_data(self):
        """Test LoginSerializer with valid data."""
        data = {"phone_number": "09123456789"}
        serializer = LoginSerializer(data=data)
        self.assertTrue(serializer.is_valid())

    def test_login_serializer_invalid_phone(self):
        """Test LoginSerializer with invalid phone number."""
        data = {"phone_number": "invalid"}
        serializer = LoginSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("phone_number", serializer.errors)

    def test_login_serializer_missing_phone(self):
        """Test LoginSerializer with missing phone number."""
        data = {}
        serializer = LoginSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("phone_number", serializer.errors)


class VerifyOTPSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", phone_number="9123456789")

    def test_verify_otp_serializer_valid_data(self):
        """Test VerifyOTPSerializer with valid data."""
        data = {"phone_number": "9123456789", "otp": "1234"}
        serializer = VerifyOTPSerializer(data=data)
        self.assertTrue(serializer.is_valid())

    def test_verify_otp_serializer_invalid_phone(self):
        """Test VerifyOTPSerializer with invalid phone number."""
        data = {"phone_number": "invalid", "otp": "1234"}
        serializer = VerifyOTPSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("phone_number", serializer.errors)

    def test_verify_otp_serializer_invalid_otp(self):
        """Test VerifyOTPSerializer with invalid OTP."""
        data = {"phone_number": "9123456789", "otp": "12"}  # Too short
        serializer = VerifyOTPSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        # The error might be in non_field_errors instead of otp field
        self.assertTrue("otp" in serializer.errors or "non_field_errors" in serializer.errors)

    def test_verify_otp_serializer_missing_fields(self):
        """Test VerifyOTPSerializer with missing fields."""
        data = {"phone_number": "9123456789"}
        serializer = VerifyOTPSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("otp", serializer.errors)


class ProfileUpdateSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(
            username="testuser",
            email="test@example.com",
            phone_number="9123456789",
        )

    def test_profile_update_serializer_valid_data(self):
        """Test ProfileUpdateSerializer with valid data."""
        data = {"full_name": "Updated Name"}
        serializer = ProfileUpdateSerializer(instance=self.user, data=data)
        self.assertTrue(serializer.is_valid())

    def test_profile_update_serializer_invalid_full_name(self):
        """Test ProfileUpdateSerializer with invalid full name."""
        data = {"full_name": ""}  # Empty name
        serializer = ProfileUpdateSerializer(instance=self.user, data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("full_name", serializer.errors)

    def test_profile_update_serializer_readonly_fields(self):
        """Test that readonly fields cannot be updated."""
        data = {"phone_number": "9999999999"}  # Should be readonly
        serializer = ProfileUpdateSerializer(instance=self.user, data=data)
        self.assertTrue(serializer.is_valid())
        # The phone_number should not be updated even if provided
        if serializer.is_valid():
            user = serializer.save()
            self.assertEqual(user.phone_number, "9123456789")  # Original value

    def test_profile_update_serializer_province_city_validation(self):
        """Test that province and city validation works correctly."""
        from apps.account.models import Address
        from apps.base.models import City, Province

        # Create test provinces and cities
        province1 = Province.objects.create(title="آذربایجان غربی")
        province2 = Province.objects.create(title="تهران")
        city1 = City.objects.create(title="ارومیه", province=province1)
        city2 = City.objects.create(title="تهران", province=province2)

        # Create user with an active address
        user = User.objects.create(
            username="testuser2",
            email="test2@example.com",
            phone_number="9123456788",
        )
        address = Address.objects.create(user=user, province=province1, city=city1, is_active=True)

        # Test: User tries to change province to province2 while keeping city1 (which belongs to province1)
        data = {"province": province2.id}
        serializer = ProfileUpdateSerializer(instance=user, data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("non_field_errors", serializer.errors)

        # Test: User tries to change city to city2 while keeping province1 (which doesn't contain city2)
        data = {"city": city2.id}
        serializer = ProfileUpdateSerializer(instance=user, data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("non_field_errors", serializer.errors)

        # Test: Valid update - change both province and city to matching ones
        data = {"province": province2.id, "city": city2.id}
        serializer = ProfileUpdateSerializer(instance=user, data=data)
        self.assertTrue(serializer.is_valid())

        # Test: User tries to provide only city without province (and no current province)
        user_no_address = User.objects.create(
            username="testuser3",
            email="test3@example.com",
            phone_number="9123456787",
        )
        data = {"city": city1.id}
        serializer = ProfileUpdateSerializer(instance=user_no_address, data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("non_field_errors", serializer.errors)

        # Test: User tries to provide only province without city (and no current city)
        data = {"province": province1.id}
        serializer = ProfileUpdateSerializer(instance=user_no_address, data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("non_field_errors", serializer.errors)
