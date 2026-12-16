import os

from django.contrib.contenttypes.models import ContentType
from django.urls import reverse
from django.urls.exceptions import NoReverseMatch
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from apps.account.serializers import UserSerializer
from apps.base.models import Favorite
from apps.courses.models import FAQ, Category, Chapter, Course, Episode, LearningPath
from apps.courses.permissions import CoursePermissionMixin
from apps.order.models import Basket
from apps.order.services import BasketService


class HTMLField(serializers.CharField):
    """
    Custom field that preserves HTML markup from CKEditor fields.
    """

    def to_representation(self, value):
        if value is None:
            return None
        return str(value)


class FAQSerializer(serializers.ModelSerializer):
    """
    Serializer for FAQ items - only shown to users with course access
    """

    class Meta:
        model = FAQ
        fields = ["id", "question", "answer", "priority"]
        read_only_fields = ["id", "priority"]


class EpisodeSerializer(serializers.ModelSerializer):
    is_watched = serializers.SerializerMethodField()
    file = serializers.SerializerMethodField()
    file_format = serializers.SerializerMethodField()
    file_url = serializers.SerializerMethodField()
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = Episode
        fields = [
            "id",
            "title",
            "file",
            "file_url",
            "download_url",
            "file_format",
            "estimated_time",
            "duration_seconds",
            "is_downloadable",
            "is_watched",
        ]
        read_only_fields = [
            "id",
            "is_watched",
            "file",
            "file_url",
            "download_url",
            "file_format",
            "duration_seconds",
            "is_downloadable",
        ]

    def get_file(self, obj):
        """
        Return file URL only if user has permission to access it.
        """
        request = self.context.get("request")
        if not request:
            return None

        # Get course permissions
        has_access = CoursePermissionMixin.user_has_course_access(
            request.user, obj.chapter.course
        )

        # Only return file URL if user has access
        if has_access and obj.file:
            return request.build_absolute_uri(obj.file.url)

        return None

    def get_file_url(self, obj):
        """Alias of `file`: same permission-gated absolute file URL."""
        return self.get_file(obj)

    def get_download_url(self, obj):
        """Absolute URL of the authenticated/enrolled-only download endpoint."""
        request = self.context.get("request")
        if not request or not obj.file or not obj.is_downloadable:
            return None
        try:
            path = reverse("courses:episode-download", kwargs={"id": obj.id})
        except NoReverseMatch:
            return None
        return request.build_absolute_uri(path)

    def get_file_format(self, obj):
        """
        Return the file format/extension of the episode file only if user has access.
        """
        request = self.context.get("request")
        if not request:
            return None

        # Get course permissions
        has_access = CoursePermissionMixin.user_has_course_access(
            request.user, obj.chapter.course
        )

        # Only return file format if user has access
        if has_access and obj.file:
            # Get file extension from the filename
            filename = obj.file.name
            _, extension = os.path.splitext(filename)
            return extension.lower().lstrip(".") if extension else None

        return None

    def get_is_watched(self, obj):
        """
        Check if the current user has watched this episode.
        Returns:
        - None: if user is not authenticated
        - True: if user has watched the episode
        - False: if user hasn't watched or track doesn't exist
        """
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return obj.is_watched_by_user(request.user)
        return None


class ChapterSerializer(serializers.ModelSerializer):
    episodes = serializers.SerializerMethodField()
    is_watched = serializers.SerializerMethodField()
    total_time = serializers.ReadOnlyField()

    class Meta:
        model = Chapter
        fields = ["id", "title", "priority", "episodes", "is_watched", "total_time"]
        read_only_fields = ["id", "episodes", "is_watched", "total_time"]

    def get_episodes(self, obj):
        """
        Get active episodes ordered by priority.
        """
        episodes = (
            obj.episodes.filter(is_active=True)
            .select_related("chapter")
            .order_by("priority")
        )
        return EpisodeSerializer(episodes, many=True, context=self.context).data

    def get_is_watched(self, obj):
        """
        Check if the current user has watched this chapter.
        Returns:
        - None: if user is not authenticated
        - True: if user has watched the chapter
        - False: if user hasn't watched or track doesn't exist
        """
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return obj.is_fully_watched_by_user(request.user)
        return None


class CategorySerializer(serializers.ModelSerializer):
    """
    Serializer for course categories
    """

    courses_count = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = [
            "id",
            "title",
            "slug",
            "is_active",
            "courses_count",
            "created_at",
        ]
        read_only_fields = ["id", "courses_count", "created_at"]
        ref_name = "CourseCategory"

    def get_courses_count(self, obj):
        """Return count of active courses in this category"""
        return obj.courses.filter(is_active=True).count()


class LearningPathCourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = ["id", "title", "slug"]


class LearningPathSerializer(serializers.ModelSerializer):
    courses = serializers.SerializerMethodField()
    course_count = serializers.SerializerMethodField()
    description = HTMLField(read_only=True)

    class Meta:
        model = LearningPath
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "image",
            "course_count",
            "courses",
        ]
        read_only_fields = ["id", "slug", "course_count", "courses"]
        ref_name = "LearningPath"

    def get_courses(self, obj):
        # Only active courses are publicly visible.
        courses = obj.courses.filter(is_active=True).order_by("title")
        return LearningPathCourseSerializer(courses, many=True, context=self.context).data

    def get_course_count(self, obj):
        return obj.courses.filter(is_active=True).count()


class CourseDetailSerializer(serializers.ModelSerializer):
    has_presenting = serializers.SerializerMethodField()
    is_free = serializers.ReadOnlyField()
    final_price = serializers.ReadOnlyField()
    has_discount = serializers.ReadOnlyField()
    is_watched = serializers.SerializerMethodField()
    description = serializers.SerializerMethodField()
    chapters = serializers.SerializerMethodField()
    author = serializers.StringRelatedField()
    category = CategorySerializer(read_only=True)
    total_time = serializers.ReadOnlyField()
    total_chapters_count = serializers.ReadOnlyField()
    total_episodes_count = serializers.ReadOnlyField()
    has_access = serializers.SerializerMethodField()
    is_in_basket = serializers.SerializerMethodField()
    has_bought = serializers.SerializerMethodField()
    rich_content = HTMLField(read_only=True)
    prologue_text = HTMLField(read_only=True)
    prologue_file = serializers.SerializerMethodField()
    prologue_file_name = serializers.ReadOnlyField()
    presenting_text = HTMLField(read_only=True)
    presenting_url = serializers.SerializerMethodField()
    latest_watched_chapter = serializers.SerializerMethodField()
    latest_watched_episode = serializers.SerializerMethodField()
    faqs = serializers.SerializerMethodField()
    progress = serializers.SerializerMethodField()
    accessing_users_count = serializers.ReadOnlyField()
    is_favorite = serializers.SerializerMethodField()
    learning_paths = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = [
            "id",
            "title",
            "sub_title",
            "slug",
            "description_visible",
            "description",
            "goals",
            "syllabus",
            "schedule_text",
            "learning_paths",
            "rich_content",
            "prologue_text",
            "prologue_file",
            "prologue_file_name",
            "presenting_text",
            "presenting_url",
            "has_presenting",
            "author",
            "category",
            "type",
            "status",
            "level",
            "image",
            "price",
            "is_free",
            "final_price",
            "has_discount",
            "is_watched",
            "chapters",
            "total_time",
            "total_chapters_count",
            "total_episodes_count",
            "has_access",
            "is_in_basket",
            "has_bought",
            "latest_watched_chapter",
            "latest_watched_episode",
            "faqs",
            "progress",
            "accessing_users_count",
            "is_favorite",
        ]
        read_only_fields = [
            "id",
            "is_free",
            "final_price",
            "has_discount",
            "description_visible",
            "is_watched",
            "chapters",
            "total_time",
            "total_chapters_count",
            "total_episodes_count",
            "has_access",
            "is_in_basket",
            "has_bought",
            "latest_watched_chapter",
            "latest_watched_episode",
            "faqs",
            "progress",
            "accessing_users_count",
            "is_favorite",
            "learning_paths",
            "goals",
            "syllabus",
            "schedule_text",
            "prologue_text",
            "prologue_file",
            "prologue_file_name",
            "presenting_text",
            "presenting_url",
        ]

    def get_description(self, obj):
        """
        Return description HTML only when visible; otherwise return empty string.
        """
        return obj.description if obj.description_visible else ""

    def get_learning_paths(self, obj):
        """Active learning paths this course belongs to."""
        paths = obj.learning_paths.filter(is_active=True).order_by("ordering", "id")
        return [{"id": path.id, "name": path.name, "slug": path.slug} for path in paths]

    def get_is_watched(self, obj):
        """
        Check if the current user has watched this course.
        Returns:
        - None: if user is not authenticated
        - True: if user has watched the course
        - False: if user hasn't watched or track doesn't exist
        """
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return obj.is_fully_watched_by_user(request.user)
        return None

    def get_is_favorite(self, obj):
        """
        Check if the current user has favorited this course.
        Returns:
        - None: if user is not authenticated
        - True: if user has favorited the course
        - False: if user hasn't favorited the course
        """
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None

        # Use the new unified Favorite model
        content_type = ContentType.objects.get_for_model(Course)
        return Favorite.objects.filter(
            user=request.user,
            content_type=content_type,
            object_id=obj.id,
            is_favorited=True,
        ).exists()

    def get_chapters(self, obj):
        """
        Get chapters ordered by priority.
        """
        chapters = obj.chapters.all().select_related("course").order_by("priority")
        return ChapterSerializer(chapters, many=True, context=self.context).data

    def get_has_access(self, obj):
        """
        Check if the current user has access to this course.
        """
        request = self.context.get("request")
        if not request:
            return False

        return CoursePermissionMixin.user_has_course_access(request.user, obj)

    def get_is_in_basket(self, obj):
        """
        Check if the course is in the user's basket.
        Works for both authenticated and anonymous users.
        """
        request = self.context.get("request")
        if not request:
            return False

        try:
            if request.user.is_authenticated:
                # For authenticated users, check their basket
                basket = Basket.objects.get(user=request.user, is_active=True)
            else:
                # For anonymous users, check session-based basket
                session_id = BasketService.get_session_id(request)
                if not session_id:
                    return False
                basket = Basket.objects.get(session_id=session_id, is_active=True)

            # Check if course exists in basket
            return basket.items.filter(course=obj).exists()
        except Basket.DoesNotExist:
            return False

    def get_has_bought(self, obj):
        """
        Check if the user has bought this course before.
        Only works for authenticated users.
        """
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False

        if obj.is_free:
            return obj.tracks.filter(user=request.user).exists()
        return CoursePermissionMixin._user_has_purchased_course(request.user, obj)

    def get_latest_watched_chapter(self, obj):
        """
        Get the latest watched chapter for the current user.
        Returns:
        - None: if user is not authenticated or no chapter watched
        - Serialized data for the latest chapter
        """
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None

        latest_chapter = obj.get_latest_watched_chapter(request.user)
        print(
            f"DEBUG: Latest chapter for user {request.user.id} in course {obj.id}: {latest_chapter}"
        )
        if latest_chapter:
            return latest_chapter.id
        return None

    def get_latest_watched_episode(self, obj):
        """
        Get the latest watched episode for the current user.
        Returns:
        - None: if user is not authenticated or no episode watched
        - Serialized data for the latest episode
        """
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None

        latest_episode = obj.get_latest_watched_episode_from_latest_chapter(
            request.user
        )
        print(
            f"DEBUG: Latest episode for user {request.user.id} in course {obj.id}: {latest_episode}"
        )
        if latest_episode:
            return latest_episode.id
        return None

    def get_prologue_file(self, obj):
        """
        Return prologue file URL
        """
        request = self.context.get("request")

        if not request or not obj.prologue_file:
            return None

        return request.build_absolute_uri(obj.prologue_file.url)

    def get_presenting_url(self, obj):
        """
        Return presenting URL only if user has permission to access the course.
        """
        request = self.context.get("request")
        if not request or not obj.presenting_url:
            return None

        has_access = CoursePermissionMixin.user_has_course_access(request.user, obj)
        if has_access:
            return obj.presenting_url
        return None

    def get_has_presenting(self, obj):
        return bool(obj.presenting_url)

    def get_faqs(self, obj):
        faqs = obj.faqs.filter(is_active=True).order_by("-priority", "-created_at")
        return FAQSerializer(faqs, many=True, context=self.context).data

    def get_progress(self, obj):
        """
        Get the progress of the current user for this course.
        Returns:
        - None: if user is not authenticated
        - Float: percentage of episodes watched (0.0 to 100.0)
        """
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None

        return obj.get_user_progress(request.user)


class CourseListSerializer(serializers.ModelSerializer):
    is_free = serializers.ReadOnlyField()
    is_watched = serializers.SerializerMethodField()
    final_price = serializers.ReadOnlyField()
    has_discount = serializers.ReadOnlyField()
    category = CategorySerializer(read_only=True)
    total_time = serializers.SerializerMethodField()
    total_chapters_count = serializers.SerializerMethodField()
    total_episodes_count = serializers.SerializerMethodField()
    has_access = serializers.SerializerMethodField()
    is_in_basket = serializers.SerializerMethodField()
    has_bought = serializers.SerializerMethodField()
    progress = serializers.SerializerMethodField()
    accessing_users_count = serializers.ReadOnlyField()
    is_favorite = serializers.SerializerMethodField()
    author = UserSerializer(read_only=True)

    class Meta:
        model = Course
        fields = [
            "id",
            "title",
            "sub_title",
            "slug",
            "category",
            "image",
            "type",
            "status",
            "level",
            "is_free",
            "price",
            "final_price",
            "has_discount",
            "is_watched",
            "total_time",
            "total_chapters_count",
            "total_episodes_count",
            "has_access",
            "is_in_basket",
            "has_bought",
            "progress",
            "accessing_users_count",
            "is_favorite",
            "author",
            "duration_minutes",
            "sessions_count",
        ]
        read_only_fields = [
            "id",
            "is_free",
            "final_price",
            "has_discount",
            "is_watched",
            "total_time",
            "total_chapters_count",
            "total_episodes_count",
            "has_access",
            "is_in_basket",
            "has_bought",
            "progress",
            "accessing_users_count",
            "is_favorite",
            "duration_minutes",
            "sessions_count",
            "category",
        ]

    def get_is_watched(self, obj):
        """
        Check if the current user has watched this course.
        Returns:
        - None: if user is not authenticated
        - True: if user has watched the course
        - False: if user hasn't watched or track doesn't exist
        """
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return obj.is_fully_watched_by_user(request.user)
        return None

    def get_is_favorite(self, obj):
        """
        Check if the current user has favorited this course.
        Returns:
        - None: if user is not authenticated
        - True: if user has favorited the course
        - False: if user hasn't favorited the course
        """
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None

        # Use the new unified Favorite model
        content_type = ContentType.objects.get_for_model(Course)
        return Favorite.objects.filter(
            user=request.user,
            content_type=content_type,
            object_id=obj.id,
            is_favorited=True,
        ).exists()

    def get_has_access(self, obj):
        """
        Check if the current user has access to this course.
        """
        request = self.context.get("request")
        if not request:
            return False

        return CoursePermissionMixin.user_has_course_access(request.user, obj)

    def get_total_time(self, obj):
        """Get total time from property method"""
        return obj.total_time

    def get_total_chapters_count(self, obj):
        """Get total chapters count from property method"""
        return obj.total_chapters_count

    def get_total_episodes_count(self, obj):
        """Get total episodes count from property method"""
        return obj.total_episodes_count

    def get_is_in_basket(self, obj):
        """
        Check if the course is in the user's basket.
        Works for both authenticated and anonymous users.
        """
        request = self.context.get("request")
        if not request:
            return False

        try:
            if request.user.is_authenticated:
                # For authenticated users, check their basket
                basket = Basket.objects.get(user=request.user, is_active=True)
            else:
                # For anonymous users, check session-based basket
                session_id = BasketService.get_session_id(request)
                if not session_id:
                    return False
                basket = Basket.objects.get(session_id=session_id, is_active=True)

            # Check if course exists in basket
            return basket.items.filter(course=obj).exists()
        except Basket.DoesNotExist:
            return False

    def get_has_bought(self, obj):
        """
        Check if the user has bought this course before.
        Only works for authenticated users.
        """
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False

        if obj.is_free:
            return obj.tracks.filter(user=request.user).exists()
        return CoursePermissionMixin._user_has_purchased_course(request.user, obj)

    def get_progress(self, obj):
        """
        Get the progress of the current user for this course.
        Returns:
        - None: if user is not authenticated
        - Float: percentage of episodes watched (0.0 to 100.0)
        """
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None

        return obj.get_user_progress(request.user)


class AddCourseToBasketSerializer(serializers.Serializer):
    """
    Serializer for adding/subtracting courses to/from basket
    """

    course_id = serializers.IntegerField(
        help_text=_("ID of the course to add/subtract from basket")
    )
    action = serializers.ChoiceField(
        choices=[("add", "Add to basket"), ("subtract", "Subtract from basket")],
        default="add",
        help_text=_(
            "Action to perform: 'add' to add items, 'subtract' to remove items"
        ),
    )

    def validate_course_id(self, value):
        """Validate that the course exists and is available"""
        try:
            Course.objects.get(id=value, is_active=True)
        except Course.DoesNotExist as err:
            raise serializers.ValidationError(
                _("Course not found or not available.")
            ) from err

        return value

    def validate(self, data):
        """Validate course availability and existing basket items"""
        course_id = data["course_id"]
        action = data["action"]

        # Check if user already has this course in their basket
        user = self.context["request"].user
        if user.is_authenticated:
            try:
                basket = Basket.objects.get(user=user, is_active=True)
                existing_item = basket.items.filter(course_id=course_id).first()

                if action == "subtract":
                    # Validate subtraction
                    if not existing_item:
                        raise serializers.ValidationError(
                            _("Course is not in your basket.")
                        )
                else:
                    # Validate addition
                    if existing_item:
                        raise serializers.ValidationError(
                            _("This course is already in your basket.")
                        )
            except Basket.DoesNotExist:
                if action == "subtract":
                    raise serializers.ValidationError(
                        _("Course is not in your basket.")
                    ) from None
                # For addition, empty basket is fine
                pass

        return data
