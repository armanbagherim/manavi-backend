from django.contrib import admin

from core.admin import BaseModelAdmin, PersianAutocompleteSelectFilter

from .models import Gateway, GatewayLog, OrderPaymentRequest, Transaction, Wallet


@admin.register(Gateway)
class GatewayAdmin(BaseModelAdmin):
    list_display = ("title", "is_active")
    search_fields = ("title",)

    def get_queryset(self, request):
        return Gateway.all_objects.all()


@admin.register(GatewayLog)
class GatewayLogAdmin(BaseModelAdmin):
    list_display = ("gateway_service", "method", "url", "status_code", "is_successful", "response_time", "created_at")
    list_filter = ("gateway_service", "method", "is_successful", "status_code", "created_at")
    search_fields = ("transaction_reference", "user_id", "url", "error_message")
    readonly_fields = (
        "method",
        "url",
        "request_headers",
        "request_body",
        "response_body",
        "status_code",
        "error_message",
        "gateway_service",
        "transaction_reference",
        "user_id",
        "response_time",
        "is_successful",
        "created_at",
    )
    ordering = ("-created_at",)

    def has_add_permission(self, request):
        return False  # Logs should only be created by the system

    def has_change_permission(self, request, obj=None):
        return False  # Logs should not be editable


@admin.register(Wallet)
class WalletAdmin(BaseModelAdmin):
    list_display = ("user", "current_balance")
    list_filter = (("user", PersianAutocompleteSelectFilter),)
    search_fields = ("user__username", "user__email")
    autocomplete_fields = ["user"]
    list_filter_submit = True


@admin.register(OrderPaymentRequest)
class OrderPaymentRequestAdmin(BaseModelAdmin):
    list_display = ("id", "user", "order", "is_accepted")
    list_filter = (("user", PersianAutocompleteSelectFilter), ("order", PersianAutocompleteSelectFilter), "is_accepted")
    readonly_fields = ("user", "order", "is_accepted", "note", "user_selected_gateway", "transaction", "reject_transaction")
    autocomplete_fields = ["user", "order", "user_selected_gateway", "transaction", "reject_transaction"]
    fields = ["user", "order", "is_accepted", "note", "user_selected_gateway", "transaction", "reject_transaction"]
    list_filter_submit = True


@admin.register(Transaction)
class TransactionAdmin(BaseModelAdmin):
    list_display = ("id", "user", "user_identifier", "reference_id", "amount", "status")
    list_filter = (("user", PersianAutocompleteSelectFilter), ("gateway", PersianAutocompleteSelectFilter), "status", "type")
    search_fields = ("reference_id", "gateway_transaction_id", "user__username", "user__email")
    readonly_fields = (
        "user",
        "user_identifier",
        "type",
        "status",
        "reference_id",
        "amount",
        "gateway",
        "gateway_transaction_id",
        "gateway_status",
        "gateway_response_code",
        "gateway_message",
        "metadata",
        "note",
    )
    autocomplete_fields = ["user", "gateway"]
    fields = [
        "user",
        "user_identifier",
        "type",
        "status",
        "reference_id",
        "amount",
        "gateway",
        "gateway_transaction_id",
        "gateway_status",
        "gateway_response_code",
        "gateway_message",
        "metadata",
        "note",
    ]
    list_filter_submit = True
