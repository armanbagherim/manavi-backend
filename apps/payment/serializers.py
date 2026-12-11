from django.db import transaction
from jalali_date import datetime2jalali
from rest_framework import serializers

from .models import Gateway, OrderPaymentRequest, Wallet


class WalletSerializer(serializers.ModelSerializer):
    class Meta:
        model = Wallet
        fields = ["id", "current_balance", "created_at", "updated_at"]


class OrderTransactionListSerializer(serializers.ModelSerializer):
    company = serializers.ReadOnlyField(source="order.company.title")
    amount = serializers.ReadOnlyField(source="transaction.amount")
    reference_id = serializers.ReadOnlyField(source="transaction.reference_id")
    created_at = serializers.SerializerMethodField()

    class Meta:
        model = OrderPaymentRequest
        fields = ["order", "company", "amount", "created_at", "reference_id"]
        ordering = ["-transaction__created_at"]

    def get_created_at(self, obj):
        if obj.transaction and obj.transaction.created_at:
            return datetime2jalali(obj.transaction.created_at).strftime("%Y/%m/%d %H:%M:%S")
        return None


class GatewaySerializer(serializers.ModelSerializer):
    can_use = serializers.SerializerMethodField()
    service_display = serializers.SerializerMethodField()

    def get_service_display(self, gateway):
        return gateway.get_service_display()

    @transaction.atomic
    def get_can_use(self, gateway):
        from apps.payment.payment_services import AutoPayService

        user = self.context["request"].user

        service = AutoPayService.get_pay_service_by_name(gateway.service)

        return service.can_use(user.selected_company)

    class Meta:
        model = Gateway
        fields = [
            "id",
            "title",
            "logo",
            "vat",
            "service",
            "service_display",
            "description",
            "can_use",
        ]
