from django.urls import path

from .views import (
    OrderTransactionListView,
    PaymentCallbackView,
    PaymentView,
)

urlpatterns = [
    path("payment/", PaymentView.as_view(), name="payment"),
    path("payment-callback/<int:type>/<str:trans>/", PaymentCallbackView.as_view(), name="payment_callback"),
    path("user/order-transactions/", OrderTransactionListView.as_view(), name="user-order-transactions"),
]
