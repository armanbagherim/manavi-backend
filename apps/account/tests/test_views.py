from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from apps.account.models import User

User = get_user_model()


class LoginViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.login_url = reverse("user-login")
        self.user = User.objects.create(username="testuser", phone_number="9123456789")

    @patch("apps.account.views.process_phone_number")
    def test_login_success_new_user(self, mock_process_phone):
        """Test successful login for new user."""
        mock_process_phone.return_value = "9123456789"

        data = {"phone_number": "09123456789"}

        response = self.client.post(self.login_url, data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("phone_number", response.data)
        self.assertIn("message", response.data)
        # The response should contain the processed phone number
        self.assertEqual(response.data["phone_number"], "9123456789")

    @patch("apps.account.views.process_phone_number")
    def test_login_success_existing_user(self, mock_process_phone):
        """Test successful login for existing user."""
        mock_process_phone.return_value = "9123456789"

        data = {"phone_number": "09123456789"}

        response = self.client.post(self.login_url, data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("message", response.data)

    def test_login_invalid_data(self):
        """Test login with invalid data."""
        data = {"phone_number": ""}  # Invalid phone number

        response = self.client.post(self.login_url, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("phone_number", response.data)


class VerifyOTPViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.verify_url = reverse("verify-otp")
        self.user = User.objects.create(username="testuser", phone_number="9123456789")

    @patch("apps.account.views.BasketService.assign_session_basket_to_user")
    def test_verify_otp_success(self, mock_basket_service):
        """Test successful OTP verification."""
        # Set OTP for user
        otp = self.user.set_otp()

        data = {"phone_number": "9123456789", "otp": otp}

        response = self.client.post(self.verify_url, data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("message", response.data)
        self.assertIn("tokens", response.data)
        self.assertIn("profile", response.data)

        # Verify basket service was called
        mock_basket_service.assert_called_once()

    def test_verify_otp_invalid_otp(self):
        """Test OTP verification with invalid OTP."""
        data = {"phone_number": "9123456789", "otp": "0000"}

        response = self.client.post(self.verify_url, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_verify_otp_invalid_phone(self):
        """Test OTP verification with invalid phone number."""
        data = {
            "phone_number": "9999999999",  # Non-existent phone
            "otp": "1234",
        }

        response = self.client.post(self.verify_url, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class ProfileViewSetTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.profile_url = reverse("user-profile")
        self.user = User.objects.create(
            username="testuser",
            email="test@example.com",
            phone_number="9123456789",
        )
        self.client.force_authenticate(user=self.user)

    def test_retrieve_profile_authenticated(self):
        """Test retrieving profile for authenticated user."""
        response = self.client.get(self.profile_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("id", response.data)
        self.assertIn("email", response.data)

    def test_retrieve_profile_unauthenticated(self):
        """Test retrieving profile for unauthenticated user."""
        self.client.force_authenticate(user=None)
        response = self.client.get(self.profile_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_update_profile_authenticated(self):
        """Test updating profile for authenticated user."""
        data = {"full_name": "Updated Name"}
        response = self.client.patch(self.profile_url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # The response contains a success message
        self.assertIn("message", response.data)

    def test_get_user_courses(self):
        """Test getting user's bought courses."""
        courses_url = reverse("user-courses")
        response = self.client.get(courses_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_get_user_favorites(self):
        """Test getting user's favorites."""
        favorites_url = reverse("user-favorites")
        response = self.client.get(favorites_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_get_user_order_items(self):
        """Test getting user's order items."""
        order_items_url = reverse("user-order-items")
        response = self.client.get(order_items_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class ViewPermissionsTest(APITestCase):
    def setUp(self):
        self.client = APIClient()

    def test_profile_views_require_authentication(self):
        """Test that profile views require authentication."""
        profile_url = reverse("user-profile")
        response = self.client.get(profile_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_auth_views_allow_anonymous(self):
        """Test that auth views allow anonymous access."""
        login_url = reverse("user-login")
        response = self.client.post(login_url, {"phone_number": "09123456789"})
        # Should not return 401 (unauthorized)
        self.assertNotEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
