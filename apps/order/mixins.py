from django.contrib.auth.models import AnonymousUser
from django.db import transaction
from rest_framework.permissions import AllowAny, BasePermission

from .services import BasketService


class AuthenticatedOrSessionPermission(BasePermission):
    """
    Custom permission that allows access if:
    1. User is authenticated, OR
    2. Request has x-session-id header

    This is useful for basket operations that should work for both
    authenticated users and anonymous users with session IDs.
    """

    def has_permission(self, request, view):
        # Allow if user is authenticated
        if request.user.is_authenticated:
            return True

        # Allow if x-session-id header is present
        session_id = request.headers.get("x-session-id")
        if session_id:
            return True

        # Deny access if neither condition is met
        return False


class SessionBasketMixin:
    """
    Mixin to handle basket operations for both authenticated and anonymous users.
    Uses session-based identification for anonymous users.
    Now uses BasketService for clean, efficient operations.
    """

    def get_session_id(self, request):
        """
        Get or create session ID for anonymous users.
        For authenticated users, return None.
        """
        return BasketService.get_session_id(request)

    def get_or_create_basket(self, request):
        """
        Get or create basket for the current user or session.
        """
        return BasketService.get_basket_for_request(request)

    def get_basket_queryset(self, request):
        """
        Get basket queryset optimized for the current user or session.
        """
        return BasketService.get_basket_queryset(request)


class AnonymousBasketPermissionMixin:
    """
    Mixin to allow anonymous users to access basket endpoints.
    """

    def get_permissions(self):
        """
        Allow anonymous users for basket operations.
        """
        if self.action in ["retrieve", "list", "create", "update", "partial_update", "destroy"]:
            return [AllowAny()]
        return super().get_permissions()


# Legacy function for backward compatibility - now uses BasketService
def assign_session_basket_to_user(request, user):
    """
    Assign an anonymous session basket to a user after login.
    Now uses BasketService for clean, efficient operations.

    Args:
        request: The HTTP request object
        user: The authenticated user to assign the basket to

    Returns:
        tuple: (basket, assigned) - basket object and boolean indicating if assignment occurred
    """
    return BasketService.assign_session_basket_to_user(request, user)
