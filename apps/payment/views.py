from django.db import transaction
from django.http.response import HttpResponseRedirect
from django.utils.translation import gettext_lazy as _
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.order.models import Order
from apps.payment.models import OrderPaymentRequest

from . import choice
from .models import Gateway
from .payment_services import AutoPayService
from .serializers import OrderTransactionListSerializer


class PaymentView(APIView):
    """
    API endpoint for initiating payment for the user's last pending order
    """

    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        responses={
            200: openapi.Response(
                description="Payment initiated successfully",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "msg": openapi.Schema(type=openapi.TYPE_STRING, description="Response message"),
                        "status": openapi.Schema(type=openapi.TYPE_INTEGER, description="HTTP status code"),
                        "transaction": openapi.Schema(type=openapi.TYPE_OBJECT, description="Transaction details"),
                        "terminal_url": openapi.Schema(type=openapi.TYPE_STRING, description="Payment gateway URL"),
                        "terminal_params": openapi.Schema(type=openapi.TYPE_OBJECT, description="Payment parameters"),
                        "terminal_method": openapi.Schema(type=openapi.TYPE_STRING, description="HTTP method for payment"),
                    },
                ),
            ),
            400: openapi.Response(
                description="Bad request",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "error": openapi.Schema(type=openapi.TYPE_STRING),
                    },
                ),
            ),
        },
        tags=["Payment"],
        operation_description="""
        Initiate payment for the user's last pending order.

        **Prerequisites:**
        - User must have a pending order
        - Order must have items
        - Payment method must be set for the order
        - Order must have total_price > 0

        **Response includes:**
        - Payment gateway URL to redirect user
        - Transaction details
        - Payment parameters

        **Use this endpoint for:**
        - Initiating payment for the last pending order
        - Redirecting user to payment gateway
        """,
    )
    def get(self, request, *args, **kwargs):
        with transaction.atomic():
            # Get the most recent pending order for the user
            order = Order.get_waiting_to_complete_and_pending_payment(request.user).select_for_update().first()

            if order is None:
                return Response(
                    {"error": _("No order found pending confirmation for this user.")},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if not order.items.exists():
                return Response(
                    {"error": _("This order is empty.")},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if order.payment_method is None:
                return Response(
                    {"error": _("Payment method not set for this order.")},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Get the gateway for the payment method
            try:
                gateway = Gateway.objects.get(service=order.payment_method)
            except Gateway.DoesNotExist:
                return Response(
                    {"error": _("Payment gateway not found for the selected payment method.")},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Check if there's already a payment request for this order
            order_payment_requests = OrderPaymentRequest.objects.filter(order=order)
            if not order_payment_requests:
                order_payment_request = OrderPaymentRequest.objects.create(
                    order=order,
                    user=request.user,
                    user_selected_gateway=gateway,
                )
            else:
                order_payment_request = order_payment_requests.last()

            pay_request_response = order_payment_request.pay_request(request)

            return Response(pay_request_response.to_dict(), status=status.HTTP_200_OK)


class PaymentCallbackView(APIView):
    def get(self, request, type=None, trans=None):
        return self.process_callback(request, type, trans)

    def post(self, request, type=None, trans=None):
        return self.process_callback(request, type, trans)

    def process_callback(self, request, type=None, trans=None):
        """Callback processing"""
        transaction_id = trans

        if not transaction_id:
            return Response({"error": _("Missing transaction ID")}, status=400)

        payment_request = None
        # PaymentRequest is abstract; resolve the concrete subclass by transaction reference
        # Lazy import to avoid circular dependency with community app
        from apps.community.models import DonationPaymentRequest, EventTicketPaymentRequest

        for model in (OrderPaymentRequest, DonationPaymentRequest, EventTicketPaymentRequest):
            try:
                payment_request = model.objects.get(transaction__reference_id=transaction_id)
                break
            except model.DoesNotExist:
                continue

        if payment_request is None:
            return Response({"error": _("Invalid transaction ID")}, status=404)

        frontend_callback = AutoPayService.process_payment_response(payment_request, request).url

        transaction = payment_request.transaction
        if transaction.status == choice.TRANSACTION_STATUS_SUCCESSFUL:
            payment_request.successful_request()
        else:
            payment_request.unsuccessful_request()

        return HttpResponseRedirect(frontend_callback)


class OrderTransactionListView(generics.ListAPIView):
    serializer_class = OrderTransactionListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        # Check if this is a schema generation request
        if getattr(self, "swagger_fake_view", False):
            return OrderPaymentRequest.objects.none()

        user = self.request.user
        company_ids = user.company_staffs.values_list("company_id", flat=True)

        return (
            OrderPaymentRequest.objects.select_related("transaction", "order")
            .filter(
                order__company_id__in=company_ids,
                is_accepted=True,
                transaction__isnull=False,
            )
            .order_by("-transaction__created_at")
        )
