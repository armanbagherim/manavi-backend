from __future__ import unicode_literals

from datetime import timedelta
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models, transaction
from django.http import HttpRequest
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from core.models import BaseModel

from .choice import (
    GATEWAY_SERVICES,
    SERVICE_TO_PAYMENT_METHOD,
    TRANSACTION_STATUES,
    TRANSACTION_STATUS_FAILED,
    TRANSACTION_STATUS_ON_PROCESSING,
    TRANSACTION_STATUS_SUCCESSFUL,
    TRANSACTION_TYPE_BUY,
    TRANSACTION_TYPES,
)
from .errors import InsufficientBalance
from .manager import ActiveObjects

# We'll be using BigIntegerField by default instead
# of DecimalField for simplicity. This can be configured
# though by setting `WALLET_CURRENCY_STORE_FIELD` in your
# `settings.py`.
CURRENCY_STORE_FIELD = getattr(settings, "WALLET_CURRENCY_STORE_FIELD", models.BigIntegerField)


class Transaction(BaseModel):
    # NOTE: Store Only Transaction Data. No Business Logic Here

    user = models.ForeignKey(
        to="account.User",
        verbose_name=_("User"),
        related_name="transactions",
        on_delete=models.SET_NULL,
        null=True,
    )
    # Field used to identify the user first time created transaction.
    # if the user be deleted we can know the user
    # store a unique data like email , phone number or etc
    user_identifier = models.CharField(
        max_length=300, verbose_name=_("User Identifier"), editable=False, null=True, blank=True
    )
    type = models.PositiveSmallIntegerField(
        verbose_name=_("Type"),
        choices=TRANSACTION_TYPES,
        db_index=True,
    )
    status = models.PositiveSmallIntegerField(
        verbose_name=_("Status"),
        choices=TRANSACTION_STATUES,
        db_index=True,
    )
    reference_id = models.CharField(
        max_length=36,
        unique=True,
        default=uuid4,
        verbose_name=_("Reference ID"),
        db_index=True,
    )
    amount = models.DecimalField(
        default=0,
        decimal_places=2,
        max_digits=11,
        verbose_name=_("Amount"),
    )
    gateway = models.ForeignKey(
        to="Gateway",
        verbose_name=_("Gateway"),
        db_index=True,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
    )
    gateway_transaction_id = models.CharField(
        max_length=256,
        verbose_name=_("Gateway Transaction ID"),
        blank=True,
    )
    gateway_status = models.CharField(
        max_length=256,
        verbose_name=_("Gateway Status"),
        blank=True,
    )
    gateway_response_code = models.CharField(
        max_length=256,
        verbose_name=_("Gateway Response Code"),
        blank=True,
    )
    gateway_message = models.TextField(
        verbose_name=_("Gateway Message"),
        blank=True,
        null=True,
    )
    # optional info for complex features and future develop
    metadata = models.JSONField(
        verbose_name=_("Metadata"),
        blank=True,
        default=dict,
        editable=False,
    )
    note = models.TextField(
        verbose_name=_("Note"),
        default="",
        blank=True,
    )

    class Meta:
        indexes = [
            models.Index("status", name="status_transaction_index"),
            models.Index("reference_id", name="reference_id_transaction_index"),
            models.Index("user", name="user_transaction_index"),
            models.Index("created_at", name="created_at_transaction_index"),
            # Composite index for `status` and `user`
            models.Index(fields=["status", "user"], name="status_user_transaction_index"),
        ]

    def __str__(self):
        return f"Transaction {self.id} - {self.get_status_display()}"

    def make_success(self):
        self.status = TRANSACTION_STATUS_SUCCESSFUL
        self.save()

    def make_failed(self):
        self.status = TRANSACTION_STATUS_FAILED
        self.save()

    def make_process(self):
        self.status = TRANSACTION_STATUS_ON_PROCESSING
        self.save()

    @classmethod
    def create(cls, **kwargs):
        return cls.objects.create(**kwargs)


class PaymentRequest(BaseModel):
    user = models.ForeignKey(
        to="account.User",
        verbose_name=_("User"),
        related_name="%(class)s",
        on_delete=models.SET_NULL,
        null=True,
    )
    note = models.CharField(
        max_length=524,
        verbose_name=_("Note"),
        help_text=_("Note for transaction"),
        blank=True,
    )
    is_accepted = models.BooleanField(
        verbose_name=_("Is Accepted"),
        null=True,
        blank=True,
        default=None,
        db_index=True,
        editable=False,
    )
    user_selected_gateway = models.ForeignKey(
        to="payment.Gateway",
        verbose_name=_("Gateway"),
        db_index=True,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
    )
    transaction = models.OneToOneField(
        to=Transaction,
        verbose_name=_("Transaction"),
        related_name="%(class)s_transaction",
        null=True,
        blank=True,
        editable=False,
        on_delete=models.PROTECT,
    )
    reject_transaction = models.OneToOneField(
        to=Transaction,
        verbose_name=_("Reject Transaction"),
        related_name="%(class)s_reject_transaction",
        null=True,
        blank=True,
        editable=False,
        on_delete=models.PROTECT,
    )

    class Meta:
        abstract = True

    def __str__(self) -> str:
        return f"{self.user}"

    def get_pay_service(self):
        # lazy import to avoid circular import issue
        from .payment_services import AutoPayService

        return AutoPayService

    def clean(self):
        self.validation()
        service = self.get_pay_service()
        result = service.validate_pay_request(self)
        return result

    def validation(self):
        """place all validations or model here to be execute on
        creation from admin or when trying to pay from a service"""
        if hasattr(self, "gateway") and self.gateway and not self.gateway.is_active:
            raise ValidationError(_("Selected Gateway Is Deactivate"))

    def pay_request(self, http_request: HttpRequest):
        service = self.get_pay_service()
        result = service.process_pay_request(self, http_request)
        return result

    def get_pay_type(self):
        # This method should be implemented in child classes
        # when system create transaction use this var to set transaction type
        raise NotImplementedError()

    def successful_request(self):
        # This method should be implemented in child classes
        # when the request was successful write logic here
        raise NotImplementedError()

    def unsuccessful_request(self):
        # This method should be implemented in child classes
        # when the request was is not successful write logic here
        raise NotImplementedError()

    def get_amount(self):
        pay_type = self.get_pay_type()
        if pay_type == TRANSACTION_TYPE_BUY:
            # Use the order's total_price for payment amount
            amount = self.order.total_price if self.order else None
        return amount


class OrderPaymentRequest(PaymentRequest):
    order = models.ForeignKey(
        to="order.Order",
        verbose_name=_("Order"),
        on_delete=models.CASCADE,
        db_index=True,
        related_name="payment_requests",
    )

    class Meta:
        verbose_name = _("Order Pay Request")
        verbose_name_plural = _("Order Pay Requests")

    def get_pay_type(self):
        return TRANSACTION_TYPE_BUY

    def successful_request(self):
        if not self.order or not self.user:
            return

        # Update order status to CONFIRMED when payment is successful
        self.order.status = self.order.OrderStatus.CONFIRMED
        self.order.save(update_fields=["status"])

        self.is_accepted = True
        self.save(update_fields=["is_accepted"])

    @transaction.atomic
    def unsuccessful_request(self):
        # OrderService.preparing_for_payment(self.order)
        self.is_accepted = False
        self.save(update_fields=["is_accepted"])


class Gateway(BaseModel):
    title = models.CharField(
        max_length=100,
        verbose_name=_("Title"),
    )
    logo = models.FileField(
        verbose_name=_("Logo"),
        null=True,
        blank=True,
        validators=[
            FileExtensionValidator(
                allowed_extensions=[
                    "jpg",
                    "jpeg",
                    "png",
                    "gif",
                    "webp",
                    "svg",
                ]
            )
        ],
    )
    vat = models.DecimalField(
        default=0,
        decimal_places=2,
        max_digits=11,
        verbose_name=_("Vat"),
    )
    service = models.CharField(
        verbose_name=_("Service"),
        choices=GATEWAY_SERVICES,
        max_length=20,
    )
    description = models.CharField(
        verbose_name=_("Description"),
        max_length=1000,
        default="",
        help_text=_("Description On Payment Page For Users"),
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name=_("Is Active"),
    )

    objects = ActiveObjects()
    all_objects = models.Manager()

    class Meta:
        verbose_name = _("Gateway")
        verbose_name_plural = _("Gateways")
        indexes = [
            models.Index("service", name="service_index"),
        ]

    def __str__(self):
        return self.get_service_display()

    @property
    def payment_method(self):
        return SERVICE_TO_PAYMENT_METHOD.get(self.service)


class Wallet(BaseModel):
    user = models.OneToOneField(
        to="account.User",
        verbose_name=_("User"),
        related_name="user_wallet",
        on_delete=models.CASCADE,
    )
    current_balance = CURRENCY_STORE_FIELD(
        verbose_name=_("Current Balance"),
        default=0,
        help_text=_("Current balance of the wallet"),
    )

    class Meta:
        verbose_name = _("wallet")
        verbose_name_plural = _("wallets")
        indexes = [
            models.Index("user", name="wallet_user_index"),
        ]

    def __str__(self):
        return f"Wallet for {self.user} - Balance: {self.current_balance}"

    def _deposit(self, value):
        """Deposits a value to the wallet."""
        self.current_balance += value
        self.save()

    def _withdraw(self, value):
        """Withdraw's a value from the wallet."""
        if self.current_balance < value:
            raise InsufficientBalance("This wallet has insufficient balance.")
        self.current_balance -= value
        self.save()

    @classmethod
    def transfer(cls, src_id, dst_id, value):
        """Transfers an value to another wallet."""
        with transaction.atomic():
            src_wallet = cls.objects.select_for_update().get(id=src_id)
            dst_wallet = cls.objects.select_for_update().get(id=dst_id)
            src_wallet._withdraw(value=value)
            dst_wallet._deposit(value=value)

    @classmethod
    def deposit(cls, id, value):
        """Deposits a value to a wallet."""
        with transaction.atomic():
            wallet = cls.objects.select_for_update().get(id=id)
            wallet._deposit(value=value)

    @classmethod
    def withdraw(cls, id, value):
        """Withdraws a value from a wallet."""
        with transaction.atomic():
            wallet = cls.objects.select_for_update().get(id=id)
            wallet._withdraw(value=value)


class GatewayLog(BaseModel):
    """Model for logging payment gateway interactions and debugging"""

    # Basic request information
    method = models.CharField(
        max_length=10,
        verbose_name=_("HTTP Method"),
        help_text=_("HTTP method used (GET, POST, etc.)"),
    )
    url = models.URLField(
        verbose_name=_("URL"),
        help_text=_("URL that was called"),
    )

    # Request details
    request_headers = models.JSONField(
        verbose_name=_("Request Headers"),
        help_text=_("Headers sent with the request"),
        null=True,
        blank=True,
        default=dict,
    )
    request_body = models.JSONField(
        verbose_name=_("Request Body"),
        help_text=_("Body sent with the request"),
        null=True,
        blank=True,
        default=dict,
    )

    # Response details
    response_body = models.JSONField(
        verbose_name=_("Response Body"),
        help_text=_("Response received from the gateway"),
        null=True,
        blank=True,
        default=dict,
    )
    status_code = models.IntegerField(
        verbose_name=_("Status Code"),
        help_text=_("HTTP status code received"),
        null=True,
        blank=True,
    )

    # Error handling
    error_message = models.TextField(
        verbose_name=_("Error Message"),
        help_text=_("Error message if any"),
        null=True,
        blank=True,
    )

    # Additional context
    gateway_service = models.CharField(
        max_length=50,
        verbose_name=_("Gateway Service"),
        help_text=_("Name of the payment gateway service"),
        null=True,
        blank=True,
    )
    transaction_reference = models.CharField(
        max_length=100,
        verbose_name=_("Transaction Reference"),
        help_text=_("Reference ID of the related transaction"),
        null=True,
        blank=True,
        db_index=True,
    )
    user_id = models.IntegerField(
        verbose_name=_("User ID"),
        help_text=_("ID of the user making the payment"),
        null=True,
        blank=True,
        db_index=True,
    )

    # Performance tracking
    response_time = models.FloatField(
        verbose_name=_("Response Time"),
        help_text=_("Response time in seconds"),
        null=True,
        blank=True,
    )

    # Status tracking
    is_successful = models.BooleanField(
        verbose_name=_("Is Successful"),
        help_text=_("Whether the request was successful"),
        default=False,
        db_index=True,
    )

    class Meta:
        verbose_name = _("Gateway Log")
        verbose_name_plural = _("Gateway Logs")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["gateway_service", "created_at"], name="gateway_service_created_idx"),
            models.Index(fields=["transaction_reference", "created_at"], name="transaction_ref_created_idx"),
            models.Index(fields=["user_id", "created_at"], name="user_id_created_idx"),
            models.Index(fields=["is_successful", "created_at"], name="success_created_idx"),
        ]

    def __str__(self):
        return f"{self.gateway_service or 'Unknown'} - {self.method} {self.url} - {self.created_at}"

    @classmethod
    def log_request(cls, **kwargs):
        """Convenience method to create a log entry"""
        return cls.objects.create(**kwargs)

    @classmethod
    def get_recent_logs(cls, gateway_service=None, transaction_ref=None, user_id=None, limit=50):
        """Get recent logs with optional filtering"""
        queryset = cls.objects.all()

        if gateway_service:
            queryset = queryset.filter(gateway_service=gateway_service)
        if transaction_ref:
            queryset = queryset.filter(transaction_reference=transaction_ref)
        if user_id:
            queryset = queryset.filter(user_id=user_id)

        return queryset[:limit]

    @classmethod
    def get_failed_logs(cls, days=7):
        """Get failed logs from the last N days"""

        cutoff_date = timezone.now() - timedelta(days=days)
        return cls.objects.filter(is_successful=False, created_at__gte=cutoff_date).order_by("-created_at")
