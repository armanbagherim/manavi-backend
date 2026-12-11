from django.contrib.auth import get_user_model
from django.db import transaction
from django_lifecycle import LifecycleModel

from apps.courses.permissions import CoursePermissionMixin
from apps.shop.permissions import ProductPermissionMixin

from .models import Basket

User = get_user_model()


class BasketService:
    """
    Service class for handling basket operations with django_lifecycle hooks.
    Provides clean, efficient, and readable basket management.
    """

    @staticmethod
    def get_or_create_basket(user=None, session_id=None):
        """
        Get or create a basket for a user or session.

        Args:
            user: Authenticated user (optional)
            session_id: Session ID for anonymous users (optional)

        Returns:
            tuple: (basket, created)
        """
        return Basket.get_or_create_basket(user=user, session_id=session_id)

    @staticmethod
    def get_session_id(request):
        """
        Get session ID from request headers for anonymous users.
        For authenticated users, return None.

        Args:
            request: HTTP request object

        Returns:
            str or None: Session ID for anonymous users, None for authenticated users
        """
        if request.user.is_authenticated:
            return None

        # Get session ID from request headers
        session_id = request.headers.get("x-session-id")
        return session_id

    @staticmethod
    def get_basket_for_request(request):
        """
        Get or create basket for the current request (user or session).

        Args:
            request: HTTP request object

        Returns:
            Basket: The basket object
        """
        if request.user.is_authenticated:
            basket, created = Basket.get_or_create_basket(user=request.user)
        else:
            session_id = BasketService.get_session_id(request)
            basket, created = Basket.get_or_create_basket(session_id=session_id)

        return basket

    @staticmethod
    def get_basket_queryset(request):
        """
        Get basket queryset optimized for the current user or session.

        Args:
            request: HTTP request object

        Returns:
            QuerySet: Optimized basket queryset
        """
        if request.user.is_authenticated:
            return Basket.objects.filter(user=request.user, is_active=True).prefetch_related("items__product", "items__course")
        else:
            session_id = BasketService.get_session_id(request)
            return Basket.objects.filter(session_id=session_id, is_active=True).prefetch_related(
                "items__product", "items__course"
            )

    @staticmethod
    def assign_session_basket_to_user(request, user):
        """
        Assign an anonymous session basket to a user after login.
        Uses django_lifecycle hooks for clean state management.

        Args:
            request: The HTTP request object
            user: The authenticated user to assign the basket to

        Returns:
            tuple: (basket, assigned) - basket object and boolean indicating if assignment occurred
        """
        if not user.is_authenticated:
            return None, False

        session_id = request.headers.get("x-session-id")
        if not session_id:
            return None, False

        try:
            with transaction.atomic():
                # Find the session basket
                session_basket = Basket.objects.select_for_update().get(session_id=session_id, is_active=True)

                # Check if user already has a basket
                user_basket = Basket.objects.filter(user=user, is_active=True).first()

                if user_basket:
                    # User has existing basket, merge items from session basket
                    BasketService._merge_baskets(user_basket, session_basket)

                    # Deactivate session basket
                    session_basket.is_active = False
                    session_basket.save()

                    return user_basket, True
                else:
                    # User has no basket, assign session basket to user
                    # This will trigger the lifecycle hook
                    session_basket.assign_to_user(user)

                    return session_basket, True

        except Basket.DoesNotExist:
            return None, False

    @staticmethod
    def _merge_baskets(target_basket, source_basket):
        """
        Merge items from source basket into target basket.
        Skip courses and digital products that the user has already purchased.

        Args:
            target_basket: Basket to merge items into
            source_basket: Basket to merge items from
        """
        # Get user from target basket
        user = target_basket.user

        for item in source_basket.items.all():
            # Check if item already exists in target basket
            existing_item = target_basket.items.filter(product=item.product, course=item.course).first()

            if existing_item:
                # For digital products and courses, quantity should always be 1
                # For physical products, add quantities together
                if item.product and item.product.is_digital:
                    # Digital product - keep quantity as 1, don't add
                    pass
                elif item.course:
                    # Course - keep quantity as 1, don't add
                    pass
                else:
                    # Physical product - add quantities together
                    existing_item.quantity += item.quantity
                    existing_item.save()
            else:
                # Check if user has already purchased this course or digital product
                should_add_item = True

                if item.course:
                    # Check if user has already purchased this course
                    if CoursePermissionMixin._user_has_purchased_course(user, item.course):
                        should_add_item = False
                elif (
                    item.product
                    and item.product.is_digital
                    and ProductPermissionMixin._user_has_purchased_product(user, item.product)
                ):
                    # Check if user has already purchased this digital product
                    should_add_item = False

                # Only add the item if user hasn't purchased it already
                if should_add_item:
                    # Create new item
                    item.basket = target_basket
                    item.save()
