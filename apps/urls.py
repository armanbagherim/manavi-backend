from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.account.views import AddressViewSet
from apps.landing.app_release_views import AppReleaseManifestView

# Create router for address views
address_router = DefaultRouter()
address_router.register(r"account/addresses", AddressViewSet, basename="address")

urlpatterns = [
    path("app-releases/", AppReleaseManifestView.as_view(), name="app-release-manifest"),
    path("account/", include("apps.account.urls")),
    path("base/", include("apps.base.urls")),
    path("courses/", include("apps.courses.urls")),
    path("messaging/", include("apps.messaging.urls")),
    path("blog/", include("apps.blog.urls")),
    path("shop/", include("apps.shop.urls")),
    path("order/", include("apps.order.urls")),
    path("payment/", include("apps.payment.urls")),
    path("pages/", include("apps.landing.urls")),
    path("community/", include("apps.community.urls")),
    # Include address routes as their own section
    path("", include(address_router.urls)),
]
