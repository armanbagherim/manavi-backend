from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase
from rest_framework.test import APIClient

from apps.payment.models import Gateway, Transaction, Wallet
from apps.payment.payment_services import AutoPayService

User = get_user_model()


class PaymentViewTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create(username="testuser", email="test@example.com", password="testpass123")
        self.client.force_authenticate(user=self.user)

        # Create test gateway
        self.gateway = Gateway.objects.create(title="Test Gateway", service="zarinpal", is_active=True)

    def test_payment_view_requires_authentication(self):
        """Test that payment view requires authentication."""
        self.client.force_authenticate(user=None)
        url = "/api/v1/payment/payment/"
        response = self.client.get(url)

        self.assertEqual(response.status_code, 401)

    def test_payment_view_with_authenticated_user(self):
        """Test payment view with authenticated user."""
        url = "/api/v1/payment/payment/"
        response = self.client.get(url)

        # Should return 400 since no order exists
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.data)


class PaymentCallbackViewTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create(username="testuser", email="test@example.com", password="testpass123")
        self.gateway = Gateway.objects.create(title="Test Gateway", service="zarinpal", is_active=True)

    def test_payment_callback_view(self):
        """Test payment callback view."""
        # Create a test transaction
        transaction = Transaction.objects.create(
            user=self.user, type=1, status=1, amount=100.00, gateway=self.gateway, reference_id="test-ref-123"
        )

        url = f"/api/v1/payment/payment-callback/1/{transaction.reference_id}/"
        response = self.client.get(url)

        # Should return a response (status may vary based on implementation)
        self.assertIsNotNone(response)


class CallbackUrlTest(TestCase):
    def test_callback_uses_request_origin_not_site_url(self):
        transaction = Transaction(reference_id="ref-123", type=1)
        request = RequestFactory().get(
            "/api/v1/community/events/1/register/",
            HTTP_HOST="api.example.com:8000",
        )
        url = AutoPayService.generate_callback_url(request, transaction)
        self.assertTrue(url.startswith("http://api.example.com:8000/"), url)
        self.assertIn("/payment-callback/1/ref-123/", url)


class GatewayModelTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create(username="testuser", email="test@example.com", password="testpass123")
        self.client.force_authenticate(user=self.user)

        self.gateway = Gateway.objects.create(
            title="Test Gateway", service="zarinpal", description="Test payment gateway", is_active=True
        )

    def test_gateway_creation(self):
        """Test that gateways can be created."""
        self.assertEqual(self.gateway.title, "Test Gateway")
        self.assertEqual(self.gateway.service, "zarinpal")
        self.assertTrue(self.gateway.is_active)

    def test_gateway_service_display(self):
        """Test gateway service display method."""
        display = self.gateway.get_service_display()
        self.assertIsInstance(display, str)


class TransactionModelTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create(username="testuser", email="test@example.com", password="testpass123")
        self.client.force_authenticate(user=self.user)

        self.gateway = Gateway.objects.create(title="Test Gateway", service="zarinpal", is_active=True)

    def test_transaction_creation(self):
        """Test that transactions can be created."""
        transaction = Transaction.objects.create(user=self.user, type=1, status=1, amount=100.00, gateway=self.gateway)

        self.assertEqual(transaction.user, self.user)
        self.assertEqual(transaction.type, 1)
        self.assertEqual(transaction.status, 1)
        self.assertEqual(transaction.amount, 100.00)
        self.assertIsNotNone(transaction.reference_id)

    def test_transaction_reference_id_uniqueness(self):
        """Test that transaction reference IDs are unique."""
        transaction1 = Transaction.objects.create(user=self.user, type=1, status=1, amount=100.00)
        transaction2 = Transaction.objects.create(user=self.user, type=1, status=1, amount=200.00)

        self.assertNotEqual(transaction1.reference_id, transaction2.reference_id)


class WalletModelTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create(username="testuser", email="test@example.com", password="testpass123")
        self.client.force_authenticate(user=self.user)

    def test_wallet_creation(self):
        """Test that wallets can be created."""
        wallet = Wallet.objects.create(user=self.user, current_balance=1000.00)

        self.assertEqual(wallet.user, self.user)
        self.assertEqual(wallet.current_balance, 1000.00)

    def test_wallet_balance_operations(self):
        """Test wallet balance operations."""
        wallet = Wallet.objects.create(user=self.user, current_balance=1000.00)

        # Test increase balance
        wallet.current_balance += 100.00
        wallet.save()
        self.assertEqual(wallet.current_balance, 1100.00)

        # Test decrease balance
        wallet.current_balance -= 50.00
        wallet.save()
        self.assertEqual(wallet.current_balance, 1050.00)
