from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.payment.models import Gateway, Transaction, Wallet

User = get_user_model()


class GatewayModelTest(TestCase):
    def setUp(self):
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
        # The actual string is in Persian, so we just check it's not empty
        str_repr = str(self.gateway)
        self.assertIsInstance(str_repr, str)
        self.assertNotEqual(str_repr, "")

    def test_gateway_service_display(self):
        """Test gateway service display method."""
        display = self.gateway.get_service_display()
        self.assertIsInstance(display, str)


class TransactionModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com", password="testpass123")
        self.gateway = Gateway.objects.create(title="Test Gateway", service="zarinpal", is_active=True)
        self.transaction = Transaction.objects.create(
            user=self.user,
            type=1,  # TRANSACTION_TYPE_BUY
            status=1,  # TRANSACTION_STATUS_ON_PROCESSING
            amount=Decimal("100.00"),
            gateway=self.gateway,
            gateway_transaction_id="test123",
            gateway_status="pending",
        )

    def test_transaction_creation(self):
        """Test transaction creation."""
        self.assertEqual(self.transaction.user, self.user)
        self.assertEqual(self.transaction.type, 1)
        self.assertEqual(self.transaction.status, 1)
        self.assertEqual(self.transaction.amount, Decimal("100.00"))
        self.assertEqual(self.transaction.gateway, self.gateway)
        self.assertIsNotNone(self.transaction.reference_id)
        self.assertIsNotNone(self.transaction.created_at)

    def test_transaction_str_representation(self):
        """Test transaction string representation."""
        str_repr = str(self.transaction)
        self.assertIsInstance(str_repr, str)
        self.assertNotEqual(str_repr, "")

    def test_transaction_reference_id_uniqueness(self):
        """Test that transaction reference IDs are unique."""
        # Create another transaction
        transaction2 = Transaction.objects.create(user=self.user, type=1, status=1, amount=Decimal("50.00"))
        self.assertNotEqual(self.transaction.reference_id, transaction2.reference_id)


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
