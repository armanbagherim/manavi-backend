from django.urls import path

from .views import (
    BasketItemsView,
    BasketSummaryView,
    BasketView,
    OrderCreateView,
    OrderDetailView,
    OrderListView,
    OrderPreviewView,
    PaymentMethodsView,
    ShippingMethodsView,
)

app_name = "order"

urlpatterns = [
    # Basket endpoints
    path("basket/", BasketView.as_view(), name="basket"),
    path("basket/summary/", BasketSummaryView.as_view(), name="basket-summary"),
    path("basket/items/", BasketItemsView.as_view(), name="basket-items"),
    # Order creation process
    path("preview/", OrderPreviewView.as_view(), name="order-preview"),
    path("create/", OrderCreateView.as_view(), name="order-create"),
    # Order management
    # path("orders/", OrderListView.as_view(), name="order-list"),
    # path("orders/<int:pk>/", OrderDetailView.as_view(), name="order-detail"),
    # Utility endpoints
    path("payment-methods/", PaymentMethodsView.as_view(), name="payment-methods"),
    path("shipping-methods/", ShippingMethodsView.as_view(), name="shipping-methods"),
]
