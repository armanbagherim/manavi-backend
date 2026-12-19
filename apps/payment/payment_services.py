import json
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass

import requests
from django.conf import settings
from django.db import transaction as db_transaction
from django.forms import ValidationError
from django.forms.models import model_to_dict
from django.http import HttpRequest
from django.http.response import HttpResponseRedirect
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from rest_framework import status

from . import choice
from .choice import GATEWAY_SERVICE_ZARINPAL
from .models import GatewayLog, PaymentRequest, Transaction

PAYMENT_REDIRECT_FRONT = "payment/callback/"


@dataclass
class PayRequestResponse:
    msg: str
    status: int
    transaction: Transaction
    terminal_url: str
    terminal_params: dict
    terminal_method: str

    def to_dict(self):
        return {
            "msg": self.msg,
            "status": self.status,
            "transaction": model_to_dict(self.transaction),
            "terminal_url": self.terminal_url,
            "terminal_params": self.terminal_params,
            "terminal_method": self.terminal_method,
        }


class BasePayService(ABC):
    logs = []  # Class-level logs storage

    @abstractmethod
    def process_pay_request(
        self, pay_request: PaymentRequest, http_request: HttpRequest
    ) -> PayRequestResponse:
        """in this step we init a payment transaction and return a terminal url along other data"""
        ...

    @abstractmethod
    def process_payment_response(
        self, pay_request: PaymentRequest, http_request: HttpRequest
    ): ...
    @abstractmethod
    def validate_pay_request(self, pay_request: PaymentRequest): ...

    @abstractmethod
    def is_forbidden_by_admin(self, company): ...

    @abstractmethod
    def can_use(self, company): ...

    def process_automatic_success(
        self, pay_request: PaymentRequest, http_request: HttpRequest
    ) -> PayRequestResponse:
        """
        Process automatic success for low-value orders (0-1000).
        This method creates a successful transaction without going through payment gateway.
        """
        amount = pay_request.get_amount()
        if amount is None:
            raise ValidationError(_("Amount cannot be None."))

        payment_transaction = Transaction(
            amount=amount,
            gateway=pay_request.user_selected_gateway,
            note=_(
                "Automatic success for low-value order [%(arg1)s] with amount [%(arg2)s]"
            )
            % {
                "arg1": (
                    pay_request.order.pk if hasattr(pay_request, "order") else "N/A"
                ),
                "arg2": amount,
            },
            type=pay_request.get_pay_type(),
            status=choice.TRANSACTION_STATUS_SUCCESSFUL,
            user=pay_request.user,
            gateway_transaction_id=f"AUTO_SUCCESS_{pay_request.order.pk if hasattr(pay_request, 'order') else 'N/A'}",
            user_identifier=pay_request.user.email
            or pay_request.user.phone_number
            or pay_request.user.username,
            gateway_status=200,
            gateway_message={"auto_success": True, "reason": "low_value_order"},
        )
        pay_request.transaction = payment_transaction
        payment_transaction.save()

        # Mark payment request as successful immediately
        pay_request.successful_request()

        # Log the automatic success
        self.log(
            method="AUTO",
            url="automatic_success",
            request_headers={},
            request_body={
                "amount": amount,
                "order_id": (
                    pay_request.order.pk if hasattr(pay_request, "order") else "N/A"
                ),
            },
            response_body={
                "status": "success",
                "message": "Automatic success for low-value order",
            },
            status_code=200,
            response_time=0.0,
            transaction_reference=payment_transaction.reference_id,
            user_id=pay_request.user.id if pay_request.user else None,
            is_successful=True,
            error_message=None,
        )

        return PayRequestResponse(
            msg=_("Order automatically confirmed for low-value purchase"),
            status=status.HTTP_200_OK,
            transaction=payment_transaction,
            terminal_url=self.generate_fronted_callback_url(payment_transaction),
            terminal_params={},
            terminal_method="GET",
        )

    @staticmethod
    def generate_callback_url(
        http_request: HttpRequest, transaction: Transaction
    ) -> str:
        callback = reverse(
            "payment_callback",
            kwargs={"trans": transaction.reference_id, "type": transaction.type},
        )

        # Build from the actual API request the browser just made. SITE_URL
        # may point at the frontend origin, which 404s the gateway's
        # "back to merchant" button and breaks the return flow.
        if http_request is not None:
            return http_request.build_absolute_uri(callback)

        backend_url = settings.SITE_URL.rstrip("/")
        return backend_url + callback

    @staticmethod
    def generate_fronted_callback_url(transaction: Transaction):
        base_url: str = str(settings.FRONT_URL).strip("/") + "/"
        path = base_url + PAYMENT_REDIRECT_FRONT.lstrip("/")

        # Simplify status to just success or failed
        status_param = (
            "success"
            if transaction.status == choice.TRANSACTION_STATUS_SUCCESSFUL
            else "failed"
        )
        return f"{path}?txId={transaction.reference_id}&status={status_param}"

    def log(self, **data):
        """Store logs in memory instead of hitting the database immediately."""
        # Add gateway service name to the log data
        data["gateway_service"] = getattr(self, "service_name", "unknown")
        BasePayService.logs.append(data)

    def flush(self):
        """Write all logs to the database in bulk."""
        if BasePayService.logs:
            log_objects = []
            for log_data in BasePayService.logs:
                # Extract timing data if available
                response_time = log_data.pop("response_time", None)
                is_successful = log_data.pop("is_successful", False)

                log_objects.append(
                    GatewayLog(
                        method=log_data.get("method", ""),
                        url=log_data.get("url", ""),
                        request_headers=log_data.get("request_headers", {}),
                        request_body=log_data.get("request_body", {}),
                        response_body=log_data.get("response_body", {}),
                        status_code=log_data.get("status_code"),
                        error_message=log_data.get("error_message"),
                        gateway_service=log_data.get("gateway_service"),
                        transaction_reference=log_data.get("transaction_reference"),
                        user_id=log_data.get("user_id"),
                        response_time=response_time,
                        is_successful=is_successful,
                    )
                )

            GatewayLog.objects.bulk_create(log_objects)
            BasePayService.logs.clear()

    def _get_zarinpal_error_message(self, status_code: int, response_json: dict) -> str:
        """
        Helper to get a user-friendly error message from ZarinPal's response.
        """
        # Common ZarinPal error codes
        error_messages = {
            101: _("Invalid Merchant ID"),
            102: _("Amount is not valid"),
            103: _("Invalid callback URL"),
            104: _("Invalid authority"),
            105: _("Invalid request parameters"),
            106: _("Invalid signature"),
            107: _("Invalid request"),
            108: _("Invalid authority"),
            109: _("Invalid amount"),
            110: _("Invalid callback URL"),
        }

        # Return specific error message if available, otherwise generic message
        if status_code in error_messages:
            return error_messages[status_code]
        else:
            # Try to get error message from v4 API format first
            if "data" in response_json:
                data = response_json.get("data", {})
                message = data.get("message", "")
                if message:
                    return message

            # Try to get error message from response, fallback to generic message
            return response_json.get("errors", {}).get(
                "message", _("ZarinPal error code: {code}").format(code=status_code)
            )


class ZarinPalPayService(BasePayService):
    service_name = GATEWAY_SERVICE_ZARINPAL

    # ZarinPal configuration
    ZARINPAL_MERCHANT_ID = getattr(settings, "ZARINPAL_MERCHANT_ID", "")
    ZARINPAL_SANDBOX = getattr(
        settings, "ZARINPAL_SANDBOX", True
    )  # True for sandbox, False for production

    # URLs based on environment
    ZARINPAL_REQUEST_URL = (
        "https://sandbox.zarinpal.com/pg/v4/payment/request.json"
        if ZARINPAL_SANDBOX
        else "https://api.zarinpal.com/pg/v4/payment/request.json"
    )
    ZARINPAL_VERIFY_URL = (
        "https://sandbox.zarinpal.com/pg/v4/payment/verify.json"
        if ZARINPAL_SANDBOX
        else "https://api.zarinpal.com/pg/v4/payment/verify.json"
    )
    ZARINPAL_START_PAYMENT_URL = (
        "https://sandbox.zarinpal.com/pg/StartPay/"
        if ZARINPAL_SANDBOX
        else "https://www.zarinpal.com/pg/StartPay/"
    )

    @db_transaction.atomic
    def process_pay_request(
        self, pay_request: PaymentRequest, http_request: HttpRequest
    ):
        amount = pay_request.get_amount()
        if amount is None:
            raise ValidationError(_("Amount cannot be None."))

        # Use automatic success for low-value orders (0-1000)
        if 0 <= amount <= 1000:
            return self.process_automatic_success(pay_request, http_request)

        # Normal ZarinPal payment flow for higher amounts
        payment_transaction = Transaction(
            amount=amount,
            gateway=pay_request.user_selected_gateway,
            note=_("Pay Request [%(arg1)s] With Amount [%(arg2)s]")
            % {"arg1": pay_request.pk, "arg2": amount},
            type=pay_request.get_pay_type(),
            status=choice.TRANSACTION_STATUS_ON_PROCESSING,
            user=pay_request.user,
            gateway_transaction_id="",
            user_identifier=pay_request.user.email
            or pay_request.user.phone_number
            or pay_request.user.username,
        )
        pay_request.transaction = payment_transaction

        self.callback_url = self.generate_callback_url(
            http_request, pay_request.transaction
        )

        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        # ZarinPal payment request data
        data = {
            "merchant_id": self.ZARINPAL_MERCHANT_ID,
            "amount": int(amount),  # Amount in Toman (not Rial like SEP)
            "currency": "IRT",
            "description": f"Payment for transaction {pay_request.transaction.reference_id}",
            "callback_url": self.callback_url,
            "metadata": {
                "mobile": pay_request.user.phone_number or "",
                "email": pay_request.user.email or "",
            },
        }

        json_data = json.dumps(data)

        session = requests.Session()
        session.headers.update(headers)

        # Start timing the request
        start_time = time.time()
        http_response = session.post(url=self.ZARINPAL_REQUEST_URL, data=json_data)
        response_time = time.time() - start_time

        payment_transaction.gateway_status = http_response.status_code
        pay_request.transaction.metadata = data

        json_response = http_response.json()

        # Handle v4 API response format
        if "data" in json_response:
            # v4 API format
            data = json_response.get("data", {})
            status_code = data.get("code")
            authority = data.get("authority")
            errors = json_response.get("errors", [])
        else:
            # Legacy API format
            status_code = json_response.get("Status")
            authority = json_response.get("Authority")
            errors = []

        payment_transaction.gateway_transaction_id = authority or ""
        payment_transaction.save()

        if status_code != 100:
            # Payment request failed
            error_message = self._get_zarinpal_error_message(status_code, json_response)
            payment_transaction.make_failed()
            pay_request.save()
            response = PayRequestResponse(
                msg=_("ZarinPal payment request failed: {error}").format(
                    error=error_message
                ),
                status=status.HTTP_400_BAD_REQUEST,
                transaction=payment_transaction,
                terminal_url="",
                terminal_params={},
                terminal_method="GET",
            )
        else:
            # Payment request successful, redirect to ZarinPal payment page
            payment_url = f"{self.ZARINPAL_START_PAYMENT_URL}{authority}"
            pay_request.save()
            response = PayRequestResponse(
                msg="",
                status=status.HTTP_201_CREATED,
                transaction=payment_transaction,
                terminal_url=payment_url,
                terminal_params={},
                terminal_method="GET",
            )

        self.log(
            method="POST",
            url=self.ZARINPAL_REQUEST_URL,
            request_headers=headers,
            request_body=json_data,
            response_body=json_response,
            status_code=http_response.status_code,
            response_time=response_time,
            transaction_reference=payment_transaction.reference_id,
            user_id=pay_request.user.id if pay_request.user else None,
            is_successful=status_code == 100,
            error_message=(
                json_response.get("errors", {}).get("message")
                if status_code != 100
                else None
            ),
        )
        return response

    @db_transaction.atomic
    def process_payment_response(
        self, pay_request: PaymentRequest, http_request: HttpRequest
    ):
        amount = pay_request.get_amount()
        if amount is None:
            raise ValidationError(_("Amount cannot be None."))

        self.log(
            method="GET",
            url=http_request.build_absolute_uri(),
            request_headers=dict(http_request.headers),
            request_body=dict(http_request.GET),
            response_body={},
        )

        # Get parameters from ZarinPal callback
        authority = http_request.GET.get("Authority", "")
        status_param = http_request.GET.get("Status", "")

        if status_param != "OK":
            # User cancelled the payment
            pay_request.transaction.make_failed()
            pay_request.unsuccessful_request()
            pay_request.transaction.gateway_message = http_request.GET
            pay_request.transaction.save()
            callback_url = self.generate_fronted_callback_url(pay_request.transaction)
            return HttpResponseRedirect(callback_url)

        # For sandbox testing, simulate successful verification if authority starts with 'S'
        if self.ZARINPAL_SANDBOX and authority.startswith("S"):
            # Simulate successful sandbox verification
            pay_request.transaction.make_success()
            pay_request.transaction.gateway_transaction_id = authority
            pay_request.transaction.gateway_message = http_request.GET
            pay_request.transaction.save()

            # Call successful_request to update order status
            pay_request.successful_request()

            # Log the simulated verification
            self.log(
                method="SIMULATED",
                url="sandbox_simulation",
                request_headers={},
                request_body={"authority": authority, "amount": amount},
                response_body={
                    "code": 100,
                    "ref_id": authority,
                    "message": "Sandbox simulation successful",
                },
                status_code=200,
                response_time=0.0,
                transaction_reference=pay_request.transaction.reference_id,
                user_id=pay_request.user.id if pay_request.user else None,
                is_successful=True,
                error_message=None,
            )

            callback_url = self.generate_fronted_callback_url(pay_request.transaction)
            return HttpResponseRedirect(callback_url)

        # Verify the payment with ZarinPal (only for production or non-sandbox authorities)
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        verify_data = {
            "merchant_id": self.ZARINPAL_MERCHANT_ID,
            "authority": authority,
            "amount": int(amount),  # Amount in Toman
        }

        json_data = json.dumps(verify_data)

        session = requests.Session()
        session.headers.update(headers)

        # Start timing the verification request
        start_time = time.time()
        http_response = session.post(url=self.ZARINPAL_VERIFY_URL, data=json_data)
        response_time = time.time() - start_time

        json_response = http_response.json()

        # Handle v4 API response format
        if "data" in json_response:
            # v4 API format
            data = json_response.get("data", {})
            status_code = data.get("code")
            ref_id = data.get("ref_id")
            fee = data.get("fee")
            errors = json_response.get("errors", [])
        else:
            # Legacy API format
            status_code = json_response.get("Status")
            ref_id = json_response.get("RefID")
            fee = None
            errors = []

        if status_code == 100:
            # Payment verified successfully
            pay_request.transaction.make_success()
            pay_request.transaction.gateway_transaction_id = ref_id or authority
            pay_request.successful_request()
        else:
            # Payment verification failed
            error_message = self._get_zarinpal_error_message(status_code, json_response)
            pay_request.transaction.make_failed()
            pay_request.unsuccessful_request()
            pay_request.transaction.gateway_message = _(
                "Verification failed: {error}"
            ).format(error=error_message)

        pay_request.transaction.gateway_message = http_request.GET
        pay_request.transaction.save()

        # Log the verification request
        self.log(
            method="POST",
            url=self.ZARINPAL_VERIFY_URL,
            request_headers=headers,
            request_body=json_data,
            response_body=json_response,
            status_code=http_response.status_code,
            response_time=response_time,
            transaction_reference=pay_request.transaction.reference_id,
            user_id=pay_request.user.id if pay_request.user else None,
            is_successful=status_code == 100,
            error_message=(
                json_response.get("errors", {}).get("message")
                if status_code != 100
                else None
            ),
        )

        callback_url = self.generate_fronted_callback_url(pay_request.transaction)
        return HttpResponseRedirect(callback_url)

    def validate_pay_request(self, pay_request):
        amount = pay_request.get_amount()
        if amount < 1_000:
            raise ValidationError(_("Minimum Amount is 1,000"))

    def is_forbidden_by_admin(self, company):
        return company.forbidden_gateways.filter(
            service=ZarinPalPayService.service_name
        ).exists()

    def can_use(self, company):
        return not self.is_forbidden_by_admin(company=company)


class AutoPayService(BasePayService):
    # Add your gateway services here
    ACTIVE_GATEWAY_SERVICES: dict[str, BasePayService] = {
        choice.GATEWAY_SERVICE_ZARINPAL: ZarinPalPayService,
    }

    @classmethod
    def get_pay_service(cls, pay_request: PaymentRequest) -> BasePayService:
        service_name = pay_request.user_selected_gateway.service
        if service_name not in cls.ACTIVE_GATEWAY_SERVICES:
            raise ValidationError(_("Payment service is invalid"))
        return cls.ACTIVE_GATEWAY_SERVICES[service_name]()

    @classmethod
    def get_pay_service_by_name(cls, service_name: str) -> BasePayService:
        if service_name not in cls.ACTIVE_GATEWAY_SERVICES:
            raise ValidationError(_("Payment service is invalid"))
        return cls.ACTIVE_GATEWAY_SERVICES[service_name]()

    @classmethod
    def process_pay_request(
        cls, pay_request: PaymentRequest, http_request: HttpRequest
    ):
        service = cls.get_pay_service(pay_request)
        result = service.process_pay_request(pay_request, http_request)
        service.flush()
        return result

    @classmethod
    def process_payment_response(
        cls,
        pay_request: PaymentRequest,
        http_request: HttpRequest,
    ):
        service = cls.get_pay_service(pay_request)
        result = service.process_payment_response(pay_request, http_request)
        service.flush()
        return result

    @classmethod
    def validate_pay_request(cls, pay_request):
        pay_request.validation()
        service = cls.get_pay_service(pay_request)
        service.validate_pay_request(pay_request)
