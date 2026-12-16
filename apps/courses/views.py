import os

from django.db import transaction
from django.db.models import Case, Count, Sum, When
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.utils.translation import gettext_lazy as _
from django_filters import rest_framework as filters
from django_filters.rest_framework import DjangoFilterBackend
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics, status
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.order.mixins import AuthenticatedOrSessionPermission, SessionBasketMixin
from apps.order.models import BasketItem
from apps.order.serializers import BasketItemSerializer

from .models import (
    Category,
    ChapterTrack,
    Course,
    CourseTrack,
    Episode,
    EpisodeTrack,
    LearningPath,
)
from .permissions import CoursePermissionMixin
from .serializers import (
    AddCourseToBasketSerializer,
    CategorySerializer,
    CourseDetailSerializer,
    CourseListSerializer,
    LearningPathSerializer,
)


class CourseListView(generics.ListAPIView):
    """
    API endpoint for listing active courses with filtering capabilities.
    Shows all active courses with permission information for frontend access control.
    """

    serializer_class = CourseListSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["category", "author", "type", "status", "level"]
    search_fields = ["title", "sub_title", "description"]
    ordering_fields = [
        "title",
        "price",
        "created_at",
        "annotated_total_time",
        "annotated_total_chapters_count",
        "annotated_total_episodes_count",
    ]
    ordering = ["-created_at"]

    @swagger_auto_schema(
        responses={200: CourseListSerializer(many=True)},
        tags=["Courses"],
        operation_description="""
        Get list of active courses with comprehensive filtering and ordering options.
        Shows all active courses with permission information for frontend access control.
        """,
        manual_parameters=[
            openapi.Parameter(
                name="category",
                in_=openapi.IN_QUERY,
                description="Filter by category slug (supports Persian/Unicode)",
                type=openapi.TYPE_STRING,
                required=False,
            ),
            openapi.Parameter(
                name="author",
                in_=openapi.IN_QUERY,
                description="Filter by author ID (integer)",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
            openapi.Parameter(
                name="type",
                in_=openapi.IN_QUERY,
                description="Filter by course type",
                type=openapi.TYPE_STRING,
                required=False,
            ),
            openapi.Parameter(
                name="status",
                in_=openapi.IN_QUERY,
                description="Filter by course status",
                type=openapi.TYPE_STRING,
                required=False,
            ),
            openapi.Parameter(
                name="level",
                in_=openapi.IN_QUERY,
                description="Filter by course level (beginner, intermediate, advanced)",
                type=openapi.TYPE_STRING,
                enum=["beginner", "intermediate", "advanced"],
                required=False,
            ),
            openapi.Parameter(
                name="search",
                in_=openapi.IN_QUERY,
                description="Search in title, subtitle, and description",
                type=openapi.TYPE_STRING,
                required=False,
            ),
            openapi.Parameter(
                name="ordering",
                in_=openapi.IN_QUERY,
                description="Order results by field (prefix with '-' for descending). Options: title, price, created_at, total_time, total_chapters_count, total_episodes_count",
                type=openapi.TYPE_STRING,
                enum=[
                    "title",
                    "-title",
                    "price",
                    "-price",
                    "created_at",
                    "-created_at",
                    "total_time",
                    "-total_time",
                    "total_chapters_count",
                    "-total_chapters_count",
                    "total_episodes_count",
                    "-total_episodes_count",
                ],
                required=False,
            ),
        ],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        """
        Return all active courses with related fields for better performance.
        Permission information is included in serializers for frontend access control.
        """
        queryset = Course.objects.filter(is_active=True).select_related(
            "author", "category"
        )

        # Add annotations for computed fields to enable ordering
        queryset = queryset.annotate(
            annotated_total_chapters_count=Count("chapters"),
            annotated_total_episodes_count=Count("chapters__episodes"),
            annotated_total_time=Sum("chapters__episodes__estimated_time", default=0),
        )

        # Optimize query by prefetching course tracks and episode tracks for authenticated user
        if self.request.user.is_authenticated:
            queryset = queryset.prefetch_related("tracks", "chapters__episodes__tracks")

        return queryset

    def filter_queryset(self, queryset):
        """
        Custom filtering to handle ordering by computed fields.
        """
        queryset = super().filter_queryset(queryset)

        # Handle custom ordering for computed fields
        ordering = self.request.query_params.get("ordering", "")
        if ordering:
            # Map the user-friendly field names to annotated field names
            ordering_mapping = {
                "total_time": "annotated_total_time",
                "-total_time": "-annotated_total_time",
                "total_chapters_count": "annotated_total_chapters_count",
                "-total_chapters_count": "-annotated_total_chapters_count",
                "total_episodes_count": "annotated_total_episodes_count",
                "-total_episodes_count": "-annotated_total_episodes_count",
            }

            # Replace the ordering parameter with mapped values
            mapped_ordering = ordering_mapping.get(ordering, ordering)
            if mapped_ordering != ordering:
                queryset = queryset.order_by(mapped_ordering)

        return queryset


class RelatedCoursesView(generics.ListAPIView):
    """
    API endpoint for getting related courses for a specific course.
    Shows last 5 courses from the same category (or all courses if no category), excluding the current course.
    """

    serializer_class = CourseListSerializer

    @swagger_auto_schema(
        responses={200: CourseListSerializer(many=True)},
        tags=["Courses"],
        operation_description="""
        Get related courses for a specific course.

        **Logic:**
        - If course has category: Returns last 5 courses from same category
        - If no category: Returns last 5 most recent courses
        - Excludes current course from results

        **Use Cases:**
        - "You might also like" section on course detail page
        - Related courses sidebar
        """,
        manual_parameters=[
            openapi.Parameter(
                name="course_id",
                in_=openapi.IN_PATH,
                description="Course ID to find related courses for",
                type=openapi.TYPE_INTEGER,
                required=True,
            )
        ],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        """
        Get related courses based on category or return last 5 courses.
        If category has less than 5 courses, fill with courses from other categories.
        """
        course_id = self.kwargs.get("course_id")

        try:
            current_course = Course.objects.get(id=course_id, is_active=True)
        except Course.DoesNotExist:
            return Course.objects.none()

        # Start with active courses, excluding the current course
        queryset = Course.objects.filter(is_active=True).exclude(id=course_id)

        # If current course has a category, prioritize courses from same category
        if current_course.category:
            # Get courses from same category first
            same_category_courses = queryset.filter(
                category=current_course.category
            ).order_by("-created_at")

            # If we have 5 or more courses from same category, return first 5
            if same_category_courses.count() >= 5:
                queryset = same_category_courses[:5]
            else:
                # Get all courses from same category
                same_category_list = list(same_category_courses)

                # Get remaining courses from other categories to fill up to 5
                other_categories_courses = queryset.exclude(
                    category=current_course.category
                ).order_by("-created_at")
                remaining_needed = 5 - len(same_category_list)

                # Combine same category courses with other category courses
                queryset = same_category_list + list(
                    other_categories_courses[:remaining_needed]
                )
        else:
            # No category, just get last 5 courses
            queryset = queryset.order_by("-created_at")[:5]

        # If queryset is a list (from combining), convert back to queryset for optimization
        if isinstance(queryset, list):
            # Get the IDs and create a new queryset
            course_ids = [course.id for course in queryset]
            queryset = Course.objects.filter(id__in=course_ids).select_related(
                "author", "category"
            )

            # Preserve the order
            preserved = Case(
                *[When(pk=pk, then=pos) for pos, pk in enumerate(course_ids)]
            )
            queryset = queryset.order_by(preserved)

        # Optimize query by prefetching course tracks for authenticated user
        if self.request.user.is_authenticated:
            queryset = queryset.prefetch_related("tracks")

        return queryset


class CourseDetailView(generics.RetrieveAPIView):
    """
    API endpoint for getting course details by ID.
    Returns course details with permission information for chapters and episodes.
    """

    serializer_class = CourseDetailSerializer
    lookup_field = "id"
    lookup_url_kwarg = "id"

    @swagger_auto_schema(
        responses={
            200: CourseDetailSerializer,
            404: openapi.Response(description="Course not found"),
        },
        tags=["Courses"],
        operation_description="""
        Get detailed course information.

        **Access Control:**
        - Course details: Viewable by all users
        - Episode files: Only accessible to purchasers/free course users
        - File URLs and formats hidden for non-purchasers

        **Content:**
        - Course metadata: Always available (title, description, chapters, etc.)
        - Episode files: Only if user has access
        - Time information: Always available
        """,
        manual_parameters=[
            openapi.Parameter(
                name="id",
                in_=openapi.IN_PATH,
                description="Course ID",
                type=openapi.TYPE_INTEGER,
                required=True,
            )
        ],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        """
        Return active courses with related fields, chapters, and episodes for better performance.
        """
        queryset = (
            Course.objects.filter(is_active=True)
            .select_related("author", "category")
            .prefetch_related(
                "chapters__episodes", "chapters__episodes__tracks", "faqs"
            )
        )

        # Optimize query by prefetching tracks for authenticated user
        if self.request.user.is_authenticated:
            queryset = queryset.prefetch_related(
                "tracks", "chapters__tracks", "chapters__episodes__tracks"
            )

        return queryset


class LearningPathListView(generics.ListAPIView):
    """Public list of active learning paths with their active courses."""

    serializer_class = LearningPathSerializer

    @swagger_auto_schema(
        responses={200: LearningPathSerializer(many=True)},
        tags=["Courses"],
        operation_description="Get the list of active learning paths with nested active courses.",
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return LearningPath.objects.filter(is_active=True).prefetch_related("courses")


class LearningPathDetailView(generics.RetrieveAPIView):
    """Public detail of a single active learning path by slug."""

    serializer_class = LearningPathSerializer
    lookup_field = "slug"
    lookup_url_kwarg = "slug"

    @swagger_auto_schema(
        responses={
            200: LearningPathSerializer,
            404: openapi.Response(description="Learning path not found"),
        },
        tags=["Courses"],
        operation_description="Get a single active learning path by slug with nested active courses.",
        manual_parameters=[
            openapi.Parameter(
                name="slug",
                in_=openapi.IN_PATH,
                description="Learning path slug",
                type=openapi.TYPE_STRING,
                required=True,
            )
        ],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return LearningPath.objects.filter(is_active=True).prefetch_related("courses")


class EpisodeDownloadView(APIView):
    """Download an episode file. Requires authentication and course access."""

    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        responses={
            200: openapi.Response(description="Episode file served as an attachment"),
            403: openapi.Response(description="No access to this course"),
            404: openapi.Response(description="Episode or file not found"),
        },
        tags=["Courses"],
        operation_description="Download an episode file (authenticated, enrolled users only).",
        manual_parameters=[
            openapi.Parameter(
                name="id",
                in_=openapi.IN_PATH,
                description="Episode ID",
                type=openapi.TYPE_INTEGER,
                required=True,
            )
        ],
    )
    def get(self, request, id, *args, **kwargs):
        episode = get_object_or_404(
            Episode.objects.filter(is_active=True).select_related("chapter__course"),
            id=id,
        )

        if not CoursePermissionMixin.user_has_course_access(
            request.user, episode.chapter.course
        ):
            return Response(
                {"error": _("You don't have access to this course.")},
                status=status.HTTP_403_FORBIDDEN,
            )

        if not episode.is_downloadable:
            return Response(
                {"error": _("This episode is not downloadable.")},
                status=status.HTTP_403_FORBIDDEN,
            )

        if not episode.file:
            return Response(
                {"error": _("This episode has no file to download.")},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            file_obj = episode.file.open("rb")
        except OSError:
            return Response(
                {"error": _("File not found.")},
                status=status.HTTP_404_NOT_FOUND,
            )

        return FileResponse(
            file_obj,
            as_attachment=True,
            filename=os.path.basename(episode.file.name),
        )


class AddCourseToBasketView(generics.CreateAPIView, SessionBasketMixin):
    """
    API endpoint for adding courses to user's or session's basket.
    Supports both authenticated and anonymous users.
    """

    serializer_class = AddCourseToBasketSerializer
    permission_classes = [AuthenticatedOrSessionPermission]

    @swagger_auto_schema(
        request_body=AddCourseToBasketSerializer,
        responses={
            201: openapi.Response(
                description="Course successfully added/subtracted from basket",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "message": openapi.Schema(
                            type=openapi.TYPE_STRING, description="Success message"
                        ),
                        "basket_item": openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            nullable=True,
                            description="Updated basket item (null if item was removed)",
                        ),
                        "basket_total_items": openapi.Schema(
                            type=openapi.TYPE_INTEGER,
                            description="Total items in basket",
                        ),
                        "basket_total_price": openapi.Schema(
                            type=openapi.TYPE_INTEGER,
                            description="Total price of basket",
                        ),
                    },
                ),
            ),
            400: openapi.Response(
                description="Validation error",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "error": openapi.Schema(
                            type=openapi.TYPE_STRING, description="Error message"
                        )
                    },
                ),
            ),
            404: openapi.Response(description="Course not found"),
        },
        tags=["Courses"],
        operation_description="""
        Add or subtract a course from the user's or session's basket with comprehensive validation.

        **Access Requirements:**
        - User must be authenticated, OR
        - Request must include x-session-id header

        **Supports both authenticated and anonymous users:**
        - Authenticated users: Uses user account
        - Anonymous users: Uses session-based identification (requires x-session-id header)

        **Features:**
        - Add courses to basket (quantity always 1)
        - Subtract courses from basket (removes the course completely)
        - Course availability validation
        - Duplicate item prevention (cannot add same course twice)

        **Edge Cases Handled:**
        - Course availability check
        - Single quantity enforcement (courses can only have quantity 1)
        - Existing item validation (cannot add course if already in basket)
        - Subtraction validation (removes course completely)
        - Empty basket handling

        **Request Examples:**

        Add course:
        ```json
        {
          "course_id": 5,
          "action": "add"
        }
        ```

        Remove course:
        ```json
        {
          "course_id": 5,
          "action": "subtract"
        }
        ```
        """,
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        """
        Add or subtract course from basket with comprehensive validation and edge case handling.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        course_id = serializer.validated_data["course_id"]
        action = serializer.validated_data["action"]

        # Get or create user's or session's active basket
        basket = self.get_or_create_basket(request)

        # Get the course
        course = Course.objects.get(id=course_id, is_active=True)

        # Check if item already exists in basket
        existing_item = basket.items.filter(course_id=course_id).first()

        if action == "subtract":
            # Handle subtraction
            if not existing_item:
                return Response(
                    {"error": _("Course is not in your basket.")},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Remove item completely (courses always have quantity 1)
            existing_item.delete()
            action_message = "removed"
            basket_item = None
        else:
            # Handle addition
            if existing_item:
                # For courses, only allow one quantity - if already exists, return error
                return Response(
                    {"error": _("This course is already in your basket.")},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            else:
                # Create new basket item with quantity 1
                basket_item = BasketItem.objects.create(
                    basket=basket,
                    course=course,
                    type_item=BasketItem.ItemType.COURSE,
                    quantity=1,
                )
                action_message = "added"

        # Refresh basket to get updated totals
        basket.refresh_from_db()

        # Prepare response
        if basket_item:
            # Serialize the basket item for response
            basket_item_serializer = BasketItemSerializer(
                basket_item, context={"request": request}
            )
            basket_item_data = basket_item_serializer.data
        else:
            # Item was removed
            basket_item_data = None

        return Response(
            {
                "message": _("Course successfully {action} from basket.").format(
                    action=action_message
                ),
                "basket_item": basket_item_data,
                "basket_total_items": basket.total_items,
                "basket_total_price": basket.total_price,
            },
            status=status.HTTP_201_CREATED,
        )


class EnrollFreeCourseView(APIView):
    """Enroll an authenticated user in a free course without creating an order."""

    permission_classes = [IsAuthenticated]

    def post(self, request, course_id):
        course = get_object_or_404(Course, id=course_id, is_active=True)
        if not course.is_free:
            return Response(
                {"detail": _("Only free courses can be enrolled this way.")},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            CourseTrack.objects.get_or_create(user=request.user, course=course)
            BasketItem.objects.filter(
                basket__user=request.user,
                basket__is_active=True,
                course=course,
            ).delete()

        return Response(
            {"course_id": course.id, "enrolled": True},
            status=status.HTTP_200_OK,
        )


class CategoryListView(generics.ListAPIView):
    """
    API endpoint for listing active course categories with search and ordering capabilities.
    """

    serializer_class = CategorySerializer
    filter_backends = [OrderingFilter, SearchFilter]
    ordering_fields = ["title", "created_at"]
    ordering = ["title"]
    search_fields = ["title"]

    @swagger_auto_schema(
        responses={200: CategorySerializer(many=True)},
        tags=["Courses"],
        operation_description="""
        Get list of active course categories with search and ordering options.
        """,
        manual_parameters=[
            openapi.Parameter(
                name="search",
                in_=openapi.IN_QUERY,
                description="Search in category title",
                type=openapi.TYPE_STRING,
                required=False,
            ),
            openapi.Parameter(
                name="ordering",
                in_=openapi.IN_QUERY,
                description="Order results by field (prefix with '-' for descending). Options: title, created_at",
                type=openapi.TYPE_STRING,
                enum=["title", "-title", "created_at", "-created_at"],
                required=False,
            ),
        ],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        """
        Return only active categories with related fields for better performance.
        """
        return Category.objects.filter(is_active=True).select_related("parent")


class CourseCategoryDetailView(generics.RetrieveAPIView):
    """
    API endpoint for retrieving a single active course category by slug.
    """

    serializer_class = CategorySerializer
    lookup_field = "slug"
    lookup_url_kwarg = "slug"

    @swagger_auto_schema(
        responses={
            200: CategorySerializer,
            404: openapi.Response(description="Category not found"),
        },
        tags=["Courses"],
        operation_description="""
        Get a single active course category by slug.
        """,
        manual_parameters=[
            openapi.Parameter(
                name="slug",
                in_=openapi.IN_PATH,
                description="Category slug",
                type=openapi.TYPE_STRING,
                required=True,
            ),
        ],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        """
        Return only active categories with related fields for better performance.
        """
        return Category.objects.filter(is_active=True).select_related("parent")


class MarkEpisodeWatchedView(generics.UpdateAPIView):
    """
    API endpoint for toggling an episode's watched status.
    Automatically marks chapter and course as watched if all episodes/chapters are completed.
    """

    permission_classes = [IsAuthenticated]

    def get_serializer(self, *args, **kwargs):
        """Override to handle swagger schema generation."""
        if getattr(self, "swagger_fake_view", False):
            return None
        return super().get_serializer(*args, **kwargs)

    @swagger_auto_schema(
        request_body=None,
        responses={
            200: openapi.Response(
                description="Episode watch status toggled successfully",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "message": openapi.Schema(
                            type=openapi.TYPE_STRING, description="Success message"
                        ),
                        "episode_watched": openapi.Schema(
                            type=openapi.TYPE_BOOLEAN,
                            description="Episode watch status after toggle",
                        ),
                        "chapter_watched": openapi.Schema(
                            type=openapi.TYPE_BOOLEAN,
                            description="Chapter watch status",
                        ),
                        "course_watched": openapi.Schema(
                            type=openapi.TYPE_BOOLEAN, description="Course watch status"
                        ),
                    },
                ),
            ),
            404: openapi.Response(description="Episode not found"),
            403: openapi.Response(description="No access to this course"),
        },
        tags=["Courses"],
        operation_description="""
        Toggle an episode's watched status.

        **Features:**
        - Toggles episode watch status (watched ↔ unwatched)
        - Automatically marks chapter as watched if all episodes are watched
        - Automatically marks course as watched if all chapters are watched
        - Requires user to have access to the course
        - No request body needed

        **Usage:**
        ```
        POST /episode/{episode_id}/watch/
        ```
        """,
    )
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        """
        Toggle episode watched status. Chapter and course status are automatically updated via lifecycle hooks.
        """
        episode_id = self.kwargs.get("episode_id")

        try:
            episode = Episode.objects.get(id=episode_id, is_active=True)
        except Episode.DoesNotExist:
            return Response(
                {"error": _("Episode not found.")},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Check if user has access to the course
        if not CoursePermissionMixin.user_has_course_access(
            request.user, episode.chapter.course
        ):
            return Response(
                {"error": _("You don't have access to this course.")},
                status=status.HTTP_403_FORBIDDEN,
            )

        # Get or create episode track and toggle the status
        episode_track, created = EpisodeTrack.objects.get_or_create(
            user=request.user, episode=episode, defaults={"is_watch": True}
        )

        if created:
            # New track created with is_watch=True
            is_watched = True
        else:
            # Toggle existing track
            episode_track.is_watch = not episode_track.is_watch
            episode_track.save()
            is_watched = episode_track.is_watch

        # Get final status after all lifecycle hooks have executed
        chapter_track = ChapterTrack.objects.filter(
            user=request.user, chapter=episode.chapter
        ).first()
        course_track = CourseTrack.objects.filter(
            user=request.user, course=episode.chapter.course
        ).first()

        return Response(
            {
                "message": _("Episode watch status toggled successfully."),
                "episode_watched": is_watched,
                "chapter_watched": chapter_track.is_watch if chapter_track else False,
                "course_watched": course_track.is_watch if course_track else False,
            },
            status=status.HTTP_200_OK,
        )
