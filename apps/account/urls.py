from django.urls import path

from . import views

urlpatterns = [
    path("auth/login/", views.LoginView.as_view(), name="user-login"),
    path("auth/verify/", views.VerifyOTPView.as_view(), name="verify-otp"),
    path(
        "auth/reset-password/request/",
        views.ResetPasswordView.as_view({"post": "request_email"}),
        name="reset-password-request",
    ),
    path(
        "auth/reset-password/confirm/",
        views.ResetPasswordView.as_view({"post": "confirm_email"}),
        name="reset-password-confirm",
    ),
    path(
        "auth/reset-password/set-password/",
        views.ResetPasswordView.as_view({"post": "update_password"}),
        name="reset-password-set-password",
    ),
    path("profile/", views.ProfileViewSet.as_view({"get": "retrieve", "patch": "partial_update"}), name="user-profile"),
    path("profile/courses/", views.ProfileViewSet.as_view({"get": "courses"}), name="user-courses"),
    path("profile/favorites/", views.ProfileViewSet.as_view({"get": "favorites"}), name="user-favorites"),
    path("profile/order-items/", views.ProfileViewSet.as_view({"get": "order_items"}), name="user-order-items"),
    path("profile/payment-history/", views.ProfileViewSet.as_view({"get": "payment_history"}), name="user-payment-history"),
    path("profile/gratitude-posts/", views.ProfileViewSet.as_view({"get": "gratitude_posts"}), name="user-gratitude-posts"),
    path("profile/session-attendance/", views.ProfileViewSet.as_view({"get": "session_attendance"}), name="user-session-attendance"),
]
