from unittest.mock import Mock, patch

from django.conf import settings
from django.http import HttpRequest
from django.test import TestCase

from apps.account.models import User
from apps.account.utils import (
    generate_tokens,
    get_full_static_url,
    new_user_badge_callback,
    process_phone_number,
    send_forget_password_mail,
    send_verify_email_mail,
)


class ProcessPhoneNumberTest(TestCase):
    def test_persian_to_english_conversion(self):
        """Test Persian to English number conversion."""
        persian_phone = "۰۹۱۲۳۴۵۶۷۸۹"
        result = process_phone_number(persian_phone)
        self.assertEqual(result, "9123456789")

    def test_remove_leading_zero(self):
        """Test removing leading zero."""
        phone_with_zero = "09123456789"
        result = process_phone_number(phone_with_zero)
        self.assertEqual(result, "9123456789")

    def test_remove_plus_98_prefix(self):
        """Test removing +98 prefix."""
        phone_with_prefix = "+989123456789"
        result = process_phone_number(phone_with_prefix)
        self.assertEqual(result, "9123456789")

    def test_combined_transformations(self):
        """Test all transformations together."""
        # Persian digits + leading zero + +98 prefix
        complex_phone = "+۹۸۰۹۱۲۳۴۵۶۷۸۹"
        result = process_phone_number(complex_phone)
        self.assertEqual(result, "09123456789")

    def test_already_processed_number(self):
        """Test number that doesn't need processing."""
        clean_phone = "9123456789"
        result = process_phone_number(clean_phone)
        self.assertEqual(result, "9123456789")

    def test_empty_string(self):
        """Test empty string input."""
        result = process_phone_number("")
        self.assertEqual(result, "")

    def test_none_input(self):
        """Test None input."""
        with self.assertRaises(AttributeError):
            process_phone_number(None)


class GetFullStaticUrlTest(TestCase):
    def setUp(self):
        self.request = Mock(spec=HttpRequest)
        self.request.build_absolute_uri.return_value = "https://example.com/static/icons/facebook.png"

    def test_get_full_static_url(self):
        """Test getting full static URL."""
        relative_url = "icons/facebook.png"
        result = get_full_static_url(self.request, relative_url)

        self.assertEqual(result, "https://example.com/static/icons/facebook.png")
        self.request.build_absolute_uri.assert_called_once()

    def test_with_different_relative_url(self):
        """Test with different relative URL."""
        relative_url = "css/style.css"
        self.request.build_absolute_uri.return_value = "https://example.com/static/css/style.css"

        result = get_full_static_url(self.request, relative_url)
        self.assertEqual(result, "https://example.com/static/css/style.css")


class GenerateTokensTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")

    def test_generate_tokens(self):
        """Test token generation for user."""
        tokens = generate_tokens(self.user)

        self.assertIn("refresh", tokens)
        self.assertIn("access", tokens)
        self.assertIsInstance(tokens["refresh"], str)
        self.assertIsInstance(tokens["access"], str)

    def test_tokens_are_different_for_different_users(self):
        """Test that different users get different tokens."""
        user2 = User.objects.create(username="testuser2", email="test2@example.com")

        tokens1 = generate_tokens(self.user)
        tokens2 = generate_tokens(user2)

        self.assertNotEqual(tokens1["refresh"], tokens2["refresh"])
        self.assertNotEqual(tokens1["access"], tokens2["access"])


class NewUserBadgeCallbackTest(TestCase):
    def test_new_user_badge_callback(self):
        """Test new user badge callback returns correct count."""
        # Get current count
        current_count = new_user_badge_callback(Mock())

        # Create a user (should be counted as new)
        user = User.objects.create(username="testuser", email="test@example.com")

        count = new_user_badge_callback(Mock())
        self.assertEqual(count, current_count + 1)

    def test_new_user_badge_callback_multiple_users(self):
        """Test with multiple new users."""
        # Get current count
        current_count = new_user_badge_callback(Mock())

        # Create multiple users
        for i in range(3):
            User.objects.create(username=f"testuser{i}", email=f"test{i}@example.com")

        count = new_user_badge_callback(Mock())
        self.assertEqual(count, current_count + 3)

    def test_new_user_badge_callback_no_users(self):
        """Test with no users."""
        count = new_user_badge_callback(Mock())
        self.assertGreaterEqual(count, 0)


class EmailSendingTest(TestCase):
    def setUp(self):
        self.request = Mock(spec=HttpRequest)
        self.request.build_absolute_uri.return_value = "https://example.com/static/icons/facebook.png"

        self.user = User.objects.create(username="testuser", email="test@example.com", full_name="Test User")

    @patch("apps.account.utils.send_mail")
    def test_send_verify_email_mail(self, mock_send_mail):
        """Test sending verification email."""
        email = "test@example.com"
        name = "Test User"
        code = "1234"

        send_verify_email_mail(self.request, email, name, code)

        # Verify send_mail was called
        mock_send_mail.assert_called_once()

        # Get the call arguments
        call_args = mock_send_mail.call_args
        self.assertEqual(call_args[1]["subject"], "خوش آمدید به آموزش معنوی")
        self.assertEqual(call_args[1]["recipient_list"], [email])
        self.assertEqual(call_args[1]["from_email"], settings.EMAIL_HOST_USER)
        self.assertTrue(call_args[1]["fail_silently"])

    @patch("apps.account.utils.send_mail")
    def test_send_forget_password_mail(self, mock_send_mail):
        """Test sending forget password email."""
        email = "test@example.com"
        name = "Test User"
        code = "1234"

        send_forget_password_mail(self.request, email, name, code)

        # Verify send_mail was called
        mock_send_mail.assert_called_once()

        # Get the call arguments
        call_args = mock_send_mail.call_args
        self.assertEqual(call_args[1]["subject"], "رمز عبور آموزش معنوی خود را فراموش کرده‌اید؟ نگران نباشید!")
        self.assertEqual(call_args[1]["recipient_list"], [email])
        self.assertEqual(call_args[1]["from_email"], settings.EMAIL_HOST_USER)
        self.assertTrue(call_args[1]["fail_silently"])
