from django.contrib.auth import get_user_model
from django.test import TestCase
from decimal import Decimal

from apps.payment.models import Gateway, Wallet

User = get_user_model()


class GatewayModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com", password="testpass123")
        self.gateway = Gateway.objects.create(
            title="Test Gateway", service="zarinpal", description="Test payment gateway", is_active=True
        )

    def test_gateway_creation(self):
        """Test gateway creation."""
        self.assertEqual(self.gateway.title, "Test Gateway")
        self.assertEqual(self.gateway.service, "zarinpal")
        self.assertEqual(self.gateway.description, "Test payment gateway")
        self.assertTrue(self.gateway.is_active)
        self.assertIsNotNone(self.gateway.created_at)

    def test_gateway_str_representation(self):
        """Test gateway string representation."""
        str_repr = str(self.gateway)
        self.assertIsInstance(str_repr, str)
        self.assertNotEqual(str_repr, "")

    def test_gateway_service_display(self):
        """Test gateway service display method."""
        display = self.gateway.get_service_display()
        self.assertIsInstance(display, str)


class WalletModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com", password="testpass123")
        self.wallet = Wallet.objects.create(user=self.user, current_balance=Decimal("1000.00"))

    def test_wallet_creation(self):
        """Test wallet creation."""
        self.assertEqual(self.wallet.user, self.user)
        self.assertEqual(self.wallet.current_balance, Decimal("1000.00"))
        self.assertIsNotNone(self.wallet.created_at)

    def test_wallet_str_representation(self):
        """Test wallet string representation."""
        str_repr = str(self.wallet)
        self.assertIsInstance(str_repr, str)
        self.assertNotEqual(str_repr, "")

    def test_wallet_balance_operations(self):
        """Test wallet balance operations."""
        # Test increase balance
        self.wallet.current_balance += Decimal("100.00")
        self.wallet.save()
        self.assertEqual(self.wallet.current_balance, Decimal("1100.00"))

        # Test decrease balance
        self.wallet.current_balance -= Decimal("50.00")
        self.wallet.save()
        self.assertEqual(self.wallet.current_balance, Decimal("1050.00"))
