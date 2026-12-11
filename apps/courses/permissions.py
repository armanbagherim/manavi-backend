from django.contrib.auth import get_user_model
from django.db.models import Q

from apps.order.models import Order, OrderItem

User = get_user_model()


class CoursePermissionMixin:
    """
    Mixin to handle course access permissions.
    Provides methods to check if a user has access to courses, chapters, and episodes.
    """

    @staticmethod
    def user_has_course_access(user, course):
        """
        Check if a user has access to a course.

        Args:
            user: The user to check access for
            course: The course to check access to

        Returns:
            bool: True if user has access, False otherwise
        """
        # Anonymous users can only access free courses
        if not user.is_authenticated:
            return course.is_free

        # Free courses are accessible to all authenticated users
        if course.is_free:
            return True

        # Check if user has purchased the course
        return CoursePermissionMixin._user_has_purchased_course(user, course)

    @staticmethod
    def _user_has_purchased_course(user, course):
        """
        Check if a user has purchased a specific course.

        Args:
            user: The authenticated user
            course: The course to check

        Returns:
            bool: True if user has purchased the course, False otherwise
        """
        # Check for completed orders containing this course
        return OrderItem.objects.filter(
            order__user=user,
            course=course,
            order__status__in=[
                Order.OrderStatus.CONFIRMED,
                Order.OrderStatus.PROCESSING,
                Order.OrderStatus.SHIPPED,
                Order.OrderStatus.DELIVERED,
            ],
        ).exists()

    @staticmethod
    def filter_accessible_courses(user, queryset):
        """
        Filter a course queryset to only include courses the user has access to.

        Args:
            user: The user to filter for
            queryset: The course queryset to filter

        Returns:
            QuerySet: Filtered queryset containing only accessible courses
        """
        if not user.is_authenticated:
            # Anonymous users can only see free courses
            return queryset.filter(price=0)

        # Authenticated users can see free courses and courses they've purchased
        purchased_course_ids = OrderItem.objects.filter(
            order__user=user,
            order__status__in=[
                Order.OrderStatus.CONFIRMED,
                Order.OrderStatus.PROCESSING,
                Order.OrderStatus.SHIPPED,
                Order.OrderStatus.DELIVERED,
            ],
        ).values_list("course_id", flat=True)

        return queryset.filter(Q(price=0) | Q(id__in=purchased_course_ids))
