from django.conf import settings
from django.contrib.contenttypes.fields import GenericRelation
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import models

# from django.db.models import Q
from django.utils.translation import gettext_lazy as _
from django_lifecycle import AFTER_CREATE, AFTER_SAVE, LifecycleModel, hook
from tinymce.models import HTMLField

from apps.messaging.sms import send_tokened_sms
from core.models import BaseModel


class Discount(BaseModel):
    class DiscountType(models.TextChoices):
        PERCENT = "percent", _("Percent")
        VALUE = "value", _("Value")

    course = models.ForeignKey(
        "Course",
        verbose_name=_("Course"),
        on_delete=models.CASCADE,
        related_name="discounts",
    )
    discount_type = models.CharField(
        _("Discount Type"),
        max_length=10,
        choices=DiscountType.choices,
        default=DiscountType.PERCENT,
    )
    discount_amount = models.IntegerField(_("Discount Amount"), validators=[MinValueValidator(0)])
    is_active = models.BooleanField(_("Is Active"), default=True)

    def clean(self):
        """Validate discount amount based on type."""
        super().clean()
        if self.discount_type == self.DiscountType.PERCENT and self.discount_amount > 100:
            raise ValidationError({"discount_amount": _("Percent discount cannot exceed 100%.")})
        if (
            self.discount_type == self.DiscountType.VALUE
            and self.course
            and self.course.price is not None
            and self.discount_amount > self.course.price
        ):
            raise ValidationError({"discount_amount": _("Value discount cannot exceed the course price.")})

    def __str__(self):
        return f"{self.course.title} - {self.get_discount_type_display()}: {self.discount_amount}"

    class Meta:
        verbose_name = _("Discount")
        verbose_name_plural = _("Discounts")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["course"]),
            models.Index(fields=["discount_type"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["created_at"]),
        ]


class Course(LifecycleModel, BaseModel):
    class CourseType(models.TextChoices):
        ONLINE = "online", _("Online")
        IN_PERSON = "in_person", _("In Person")

    class CourseStatus(models.TextChoices):
        ONGOING = "ongoing", _("Ongoing")
        FINISHED = "finished", _("Finished")
        UPCOMING = "upcoming", _("Upcoming")

    class CourseLevel(models.TextChoices):
        BEGINNER = "beginner", _("Beginner")
        INTERMEDIATE = "intermediate", _("Intermediate")
        ADVANCED = "advanced", _("Advanced")

    title = models.CharField(_("Title"), max_length=255)
    sub_title = models.CharField(_("Sub Title"), max_length=255)
    description = HTMLField(_("Description"))
    description_visible = models.BooleanField(_("Description Visible"), default=True)
    author = models.ForeignKey(
        "account.User",
        verbose_name=_("Author"),
        on_delete=models.CASCADE,
        related_name="courses",
    )
    category = models.ForeignKey(
        "Category",
        verbose_name=_("Category"),
        on_delete=models.CASCADE,
        related_name="courses",
        null=True,
        blank=True,
    )
    type = models.CharField(_("Type"), max_length=20, choices=CourseType.choices, default=CourseType.ONLINE)
    status = models.CharField(
        _("Status"),
        max_length=20,
        choices=CourseStatus.choices,
        default=CourseStatus.UPCOMING,
    )
    level = models.CharField(
        _("Level"),
        max_length=20,
        choices=CourseLevel.choices,
        null=True,
        blank=True,
        default=CourseLevel.BEGINNER,
    )
    image = models.FileField(
        _("Image"),
        upload_to="courses/images/",
        null=True,
        blank=True,
        validators=[
            FileExtensionValidator(
                allowed_extensions=[
                    "jpg",
                    "jpeg",
                    "png",
                    "gif",
                    "webp",
                    "svg",
                ]
            )
        ],
    )
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    is_active = models.BooleanField(_("Is Active"), default=True)
    price = models.IntegerField(
        _("Price"),
        validators=[MinValueValidator(0)],
        null=True,
        blank=True,
        default=0,
    )
    duration_minutes = models.PositiveIntegerField(
        _("Duration (minutes)"),
        null=True,
        blank=True,
        help_text=_("Manual duration shown on cards. If empty, calculated from episodes."),
    )
    sessions_count = models.PositiveIntegerField(
        _("Sessions Count"),
        null=True,
        blank=True,
        help_text=_("Manual sessions count shown on cards. If empty, calculated from episodes."),
    )
    slug = models.SlugField(_("Slug"), max_length=255, unique=True, blank=True)
    rich_content = HTMLField(_("Rich Content"), null=True, blank=True)
    goals = models.TextField(_("Goals"), null=True, blank=True)
    syllabus = models.TextField(_("Syllabus"), null=True, blank=True)
    schedule_text = models.CharField(_("Schedule Text"), max_length=500, null=True, blank=True)

    # Prologue fields
    prologue_text = HTMLField(_("Prologue Text"), null=True, blank=True)
    prologue_file = models.FileField(_("Prologue File"), upload_to="courses/prologue/", null=True, blank=True)
    prologue_file_name = models.CharField(_("Prologue File Name"), max_length=255, null=True, blank=True)

    # Presenting fields
    presenting_text = HTMLField(_("Presenting Text"), null=True, blank=True)
    presenting_url = models.URLField(_("Presenting URL"), max_length=500, null=True, blank=True)

    comments = GenericRelation("base.Comment")

    @property
    def is_free(self):
        return self.price is not None and self.price == 0

    @property
    def active_discount(self):
        """Get the active discount for this course."""
        return self.discounts.filter(is_active=True).first()

    @property
    def final_price(self):
        """
        Calculate final price after applying active discount.
        """
        if self.price is None:
            return None
        if self.price == 0:
            return 0

        discount = self.active_discount
        if not discount:
            return self.price

        if discount.discount_type == Discount.DiscountType.PERCENT:
            discount_amount = (self.price * discount.discount_amount) // 100
        else:  # VALUE
            discount_amount = discount.discount_amount

        # Ensure discount doesn't exceed price
        discount_amount = min(discount_amount, self.price)

        return self.price - discount_amount

    @property
    def has_discount(self):
        """Check if course has an active discount."""
        return self.active_discount is not None

    @property
    def total_time(self):
        """Calculate total time of the course from all chapters."""
        total_minutes = sum(chapter.total_time for chapter in self.chapters.all())
        return total_minutes

    @property
    def total_chapters_count(self):
        """Get total number of chapters in the course."""
        return self.chapters.count()

    @property
    def total_episodes_count(self):
        """Get total number of episodes in the course."""
        return sum(chapter.episodes.count() for chapter in self.chapters.all())

    @property
    def accessing_users_count(self):
        """Get the number of unique users who have access to this course (bought or free course with tracking)."""
        # Get unique user IDs from both purchasers and trackers
        # Get users who have purchased the course (completed orders)
        purchased_user_ids = set(
            self.order_items.filter(
                order__status__in=[
                    1,
                    2,
                    3,
                    4,
                ]  # CONFIRMED, PROCESSING, SHIPPED, DELIVERED
            ).values_list("order__user_id", flat=True)
        )

        # For free courses, also get users who are tracking it
        if self.is_free:
            tracking_user_ids = set(self.tracks.values_list("user_id", flat=True))
            # Combine both sets to get unique users
            all_user_ids = purchased_user_ids.union(tracking_user_ids)
            return len(all_user_ids)
        else:
            # For paid courses, only count purchasers
            return len(purchased_user_ids)

    @hook(AFTER_SAVE, when="prologue_file", has_changed=True)
    def set_prologue_file_name_extension(self):
        if self.prologue_file:
            ext = self.prologue_file.name.split(".")[-1]
            self.prologue_file_name = f"{self.prologue_file_name}.{ext}"
            self.save(update_fields=["prologue_file_name"])

    def is_fully_watched_by_user(self, user):
        """Check if all chapters in this course are watched by the user."""
        if not user.is_authenticated:
            return False

        # Use the CourseTrack model directly for better performance
        try:
            course_track = self.tracks.get(user=user)
            return course_track.is_watch
        except CourseTrack.DoesNotExist:
            # If no track exists, calculate it and create the track
            is_watched = self._calculate_watch_status(user)
            CourseTrack.objects.create(user=user, course=self, is_watch=is_watched)
            return is_watched

    def get_latest_watched_chapter(self, user):
        """
        Get the latest chapter that the user has watched based on when they watched it.
        Returns the chapter from the most recently watched episode.
        Returns None if no episodes have been watched.
        """
        if not user.is_authenticated:
            return None

        # Get the latest watched episode and return its chapter
        latest_episode = self.get_latest_watched_episode_from_latest_chapter(user)
        return latest_episode.chapter if latest_episode else None

    def get_latest_watched_episode_from_latest_chapter(self, user):
        """
        Get the latest episode that the user has watched from the entire course.
        Returns the episode that was most recently watched.
        Returns None if no episodes have been watched.
        """
        if not user.is_authenticated:
            return None

        # Get the latest watched episode from the entire course (most recently watched)
        latest_episode = (
            self.chapters.filter(
                episodes__tracks__user=user,
                episodes__tracks__is_watch=True,
                episodes__is_active=True,
            )
            .values("episodes__id", "episodes__title", "episodes__tracks__created_at")
            .order_by("-episodes__tracks__created_at")
            .first()
        )

        if latest_episode:
            from django.apps import apps

            Episode = apps.get_model("courses", "Episode")
            return Episode.objects.get(id=latest_episode["episodes__id"])

        return None

    def get_user_progress(self, user):
        """
        Get user's progress through this course as a percentage.
        Returns the percentage of episodes the user has watched.
        Returns 0 if user is not authenticated or course has no episodes.
        """
        if not user.is_authenticated:
            return 0

        # Get total number of active episodes in the course
        total_episodes = self.total_episodes_count

        if total_episodes == 0:
            return 0

        # Get number of episodes the user has watched
        watched_episodes = Episode.objects.filter(
            chapter__course=self,
            tracks__user=user,
            tracks__is_watch=True,
            is_active=True,
        ).count()

        # Calculate percentage
        progress_percentage = (watched_episodes / total_episodes) * 100

        # Round to 1 decimal place
        return round(progress_percentage, 1)

    def _calculate_watch_status(self, user):
        """Calculate watch status by checking all chapters."""
        all_chapters = self.chapters.all()
        if not all_chapters.exists():
            return False

        watched_chapters = all_chapters.filter(tracks__user=user, tracks__is_watch=True).select_related("course")
        return watched_chapters.count() == all_chapters.count()

    def notify_course_update(self):
        """Send notifications to users when course content is updated."""
        # Use cache to prevent multiple notifications for the same course update
        cache_key = f"course_update_notification_{self.id}"
        if cache.get(cache_key):
            return

        # Set cache to prevent duplicate notifications (5 minutes expiry)
        cache.set(cache_key, True, 300)

        # Get all users who should receive notifications
        purchased_users = self.order_items.values_list("order__user", flat=True).distinct()
        tracked_users = self.tracks.values_list("user", flat=True).distinct()
        all_user_ids = list(set(list(purchased_users) + list(tracked_users)))

        # Get actual User objects
        from django.contrib.auth import get_user_model

        User = get_user_model()
        all_users = User.objects.filter(id__in=all_user_ids)

        # Get phone numbers for SMS
        order_phones = self.order_items.values_list("order__user__phone_number", flat=True).distinct()
        track_phones = self.tracks.values_list("user__phone_number", flat=True).distinct()
        all_phones = list(set(list(order_phones) + list(track_phones)))

        # Send in-app messages and push notifications
        from apps.messaging.messages_list import course_update
        from apps.messaging.models import UserMessage

        subject, message, event_type, event_data = course_update(self.title, self.id)

        for user in all_users:
            if not user:
                continue
            try:
                UserMessage.send_message(
                    user=user,
                    send_types=[
                        UserMessage.SendType.IN_APP,
                        UserMessage.SendType.NOTIFICATION,
                    ],
                    subject=subject,
                    message=message,
                    event_type=event_type,
                    event_data=event_data,
                )
            except Exception as e:
                print(f"Error sending notification to user {user.id} for course {self.id}: {e}")

        # Send SMS notifications
        for phone_number in all_phones:
            if not phone_number:
                continue
            try:
                course_url = f"{settings.FRONTEND_URL}/courses/{self.id}"
                send_tokened_sms(receptor=phone_number, template="courseupdate", tokens=[self.title, course_url])
            except Exception as e:
                print(f"Error sending SMS to {phone_number} for course {self.id}: {e}")

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = _("Course")
        verbose_name_plural = _("Courses")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["title"]),
            models.Index(fields=["author"]),
            models.Index(fields=["category"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["price"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["type"]),
            models.Index(fields=["status"]),
        ]


class LearningPath(BaseModel):
    name = models.CharField(_("Name"), max_length=255)
    slug = models.SlugField(_("Slug"), max_length=255, unique=True, blank=True)
    description = HTMLField(_("Description"), null=True, blank=True)
    image = models.FileField(
        _("Image"),
        upload_to="courses/learning-paths/",
        null=True,
        blank=True,
        validators=[
            FileExtensionValidator(
                allowed_extensions=["jpg", "jpeg", "png", "gif", "webp", "svg"]
            )
        ],
    )
    ordering = models.PositiveIntegerField(_("Ordering"), default=0)
    is_active = models.BooleanField(_("Is Active"), default=True)
    courses = models.ManyToManyField(
        Course,
        verbose_name=_("Courses"),
        related_name="learning_paths",
        blank=True,
    )

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = _("Learning Path")
        verbose_name_plural = _("Learning Paths")
        ordering = ["ordering", "id"]
        indexes = [
            models.Index(fields=["is_active"]),
            models.Index(fields=["ordering"]),
        ]


class Chapter(BaseModel):
    title = models.CharField(_("Title"), max_length=255)
    course = models.ForeignKey(
        Course,
        verbose_name=_("Course"),
        on_delete=models.CASCADE,
        related_name="chapters",
    )
    priority = models.IntegerField(_("Priority"), default=0, validators=[MinValueValidator(0)])

    @property
    def total_time(self):
        """Calculate total time of the chapter from all episodes."""
        total_minutes = sum(episode.estimated_time for episode in self.episodes.filter(is_active=True))
        return total_minutes

    def is_fully_watched_by_user(self, user):
        """Check if all episodes in this chapter are watched by the user."""
        if not user.is_authenticated:
            return False

        # Use the ChapterTrack model directly for better performance
        try:
            chapter_track = self.tracks.get(user=user)
            return chapter_track.is_watch
        except ChapterTrack.DoesNotExist:
            # If no track exists, calculate it and create the track
            is_watched = self._calculate_watch_status(user)
            ChapterTrack.objects.create(user=user, chapter=self, is_watch=is_watched)
            return is_watched

    def _calculate_watch_status(self, user):
        """Calculate watch status by checking all episodes."""
        all_episodes = self.episodes.filter(is_active=True)
        if not all_episodes.exists():
            return False

        watched_episodes = all_episodes.filter(tracks__user=user, tracks__is_watch=True).select_related("chapter")
        return watched_episodes.count() == all_episodes.count()

    @hook(AFTER_CREATE)
    def notify_course_update(self):
        """Send notifications when a new chapter is added to the course."""
        self.course.notify_course_update()

    def __str__(self):
        return f"{self.course.title} - {self.title}"

    class Meta:
        verbose_name = _("Chapter")
        verbose_name_plural = _("Chapters")
        ordering = ["course", "priority", "created_at"]
        indexes = [
            models.Index(fields=["title"]),
            models.Index(fields=["course"]),
            models.Index(fields=["priority"]),
            models.Index(fields=["created_at"]),
        ]


class Episode(BaseModel):
    title = models.CharField(_("Title"), max_length=255)
    is_active = models.BooleanField(_("Is Active"), default=True)
    file = models.FileField(_("File"), upload_to="courses/episodes/", null=True, blank=True)
    chapter = models.ForeignKey(
        Chapter,
        verbose_name=_("Chapter"),
        on_delete=models.CASCADE,
        related_name="episodes",
    )
    priority = models.IntegerField(_("Priority"), default=0, validators=[MinValueValidator(0)])
    slug = models.SlugField(_("Slug"), max_length=255, unique=True, blank=True)
    estimated_time = models.IntegerField(
        _("Estimated Time") + " (" + _("minutes") + ")",
        default=0,
        validators=[MinValueValidator(0)],
    )
    duration_seconds = models.PositiveIntegerField(
        _("Duration (seconds)"),
        null=True,
        blank=True,
        help_text=_("Exact media duration in seconds. If empty, estimated time is used."),
    )
    is_downloadable = models.BooleanField(_("Is Downloadable"), default=True)

    def is_watched_by_user(self, user):
        """Check if this episode is watched by the user."""
        if not user.is_authenticated:
            return False

        try:
            episode_track = self.tracks.get(user=user)
            return episode_track.is_watch
        except EpisodeTrack.DoesNotExist:
            return False

    @hook(AFTER_CREATE)
    def notify_course_update(self):
        """Send notifications when a new episode is added to the course."""
        self.chapter.course.notify_course_update()

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = _("Episode")
        verbose_name_plural = _("Episodes")
        ordering = ["chapter", "priority", "created_at"]
        indexes = [
            models.Index(fields=["title"]),
            models.Index(fields=["chapter"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["priority"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["estimated_time"]),
        ]


class ChapterTrack(BaseModel):
    user = models.ForeignKey(
        "account.User",
        verbose_name=_("User"),
        on_delete=models.CASCADE,
        related_name="chapter_tracks",
    )
    chapter = models.ForeignKey(
        Chapter,
        verbose_name=_("Chapter"),
        on_delete=models.CASCADE,
        related_name="tracks",
    )
    is_watch = models.BooleanField(_("Is Watched"), default=False)

    @hook(AFTER_SAVE)
    def update_course_watch_status(self):
        """Automatically update course watch status when chapter track changes"""
        # Only update if this is a real change (not initial creation with default)
        if hasattr(self, "_state") and self._state.adding:
            return

        course = self.chapter.course
        # Use direct calculation to avoid infinite loop
        all_chapters = course.chapters.all().select_related("course")
        if not all_chapters.exists():
            course_watched = False
        else:
            watched_chapters = all_chapters.filter(tracks__user=self.user, tracks__is_watch=True)
            course_watched = watched_chapters.count() == all_chapters.count()

        course_track, created = CourseTrack.objects.get_or_create(
            user=self.user, course=course, defaults={"is_watch": course_watched}
        )

        if not created and course_track.is_watch != course_watched:
            course_track.is_watch = course_watched
            course_track.save()

    def __str__(self):
        return f"Chapter Track - User: {self.user}, Chapter: {self.chapter}"

    class Meta:
        verbose_name = _("Chapter Track")
        verbose_name_plural = _("Chapter Tracks")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user"]),
            models.Index(fields=["chapter"]),
            models.Index(fields=["is_watch"]),
            models.Index(fields=["created_at"]),
        ]
        unique_together = ["user", "chapter"]


class EpisodeTrack(BaseModel):
    user = models.ForeignKey(
        "account.User",
        verbose_name=_("User"),
        on_delete=models.CASCADE,
        related_name="episode_tracks",
    )
    episode = models.ForeignKey(
        Episode,
        verbose_name=_("Episode"),
        on_delete=models.CASCADE,
        related_name="tracks",
    )
    is_watch = models.BooleanField(_("Is Watched"), default=False)

    @hook(AFTER_SAVE)
    def update_chapter_watch_status(self):
        """Automatically update chapter watch status when episode track changes"""
        # Only update if this is a real change (not initial creation with default)
        if hasattr(self, "_state") and self._state.adding:
            return

        chapter = self.episode.chapter
        # Use direct calculation to avoid infinite loop
        all_episodes = chapter.episodes.filter(is_active=True).select_related("chapter")
        if not all_episodes.exists():
            chapter_watched = False
        else:
            watched_episodes = all_episodes.filter(tracks__user=self.user, tracks__is_watch=True)
            chapter_watched = watched_episodes.count() == all_episodes.count()

        chapter_track, created = ChapterTrack.objects.get_or_create(
            user=self.user, chapter=chapter, defaults={"is_watch": chapter_watched}
        )

        if not created and chapter_track.is_watch != chapter_watched:
            chapter_track.is_watch = chapter_watched
            chapter_track.save()

    def __str__(self):
        return f"Episode Track - User: {self.user}, Episode: {self.episode}"

    class Meta:
        verbose_name = _("Episode Track")
        verbose_name_plural = _("Episode Tracks")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user"]),
            models.Index(fields=["episode"]),
            models.Index(fields=["is_watch"]),
            models.Index(fields=["created_at"]),
        ]
        unique_together = ["user", "episode"]


class CourseTrack(BaseModel):
    user = models.ForeignKey(
        "account.User",
        verbose_name=_("User"),
        on_delete=models.CASCADE,
        related_name="course_tracks",
    )
    course = models.ForeignKey(
        Course,
        verbose_name=_("Course"),
        on_delete=models.CASCADE,
        related_name="tracks",
    )
    is_watch = models.BooleanField(_("Is Watched"), default=False)

    def __str__(self):
        return f"Course Track - User: {self.user}, Course: {self.course}"

    class Meta:
        verbose_name = _("Course Track")
        verbose_name_plural = _("Course Tracks")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user"]),
            models.Index(fields=["course"]),
            models.Index(fields=["is_watch"]),
            models.Index(fields=["created_at"]),
        ]
        unique_together = ["user", "course"]


class FavoriteCourse(BaseModel):
    user = models.ForeignKey(
        "account.User",
        verbose_name=_("User"),
        on_delete=models.CASCADE,
        related_name="favorite_courses",
    )
    course = models.ForeignKey(
        Course,
        verbose_name=_("Course"),
        on_delete=models.CASCADE,
        related_name="favorited_by",
    )
    is_favorited = models.BooleanField(_("Is Favorited"), default=True)

    def __str__(self):
        return f"Favorite - User: {self.user}, Course: {self.course}"

    class Meta:
        verbose_name = _("Favorite Course")
        verbose_name_plural = _("Favorite Courses")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user"]),
            models.Index(fields=["course"]),
            models.Index(fields=["is_favorited"]),
            models.Index(fields=["created_at"]),
        ]
        unique_together = ["user", "course"]


class FAQ(BaseModel):
    """
    FAQ model for courses - only manageable by admins
    """

    course = models.ForeignKey(Course, verbose_name=_("Course"), on_delete=models.CASCADE, related_name="faqs")
    question = models.CharField(_("Question"), max_length=500)
    answer = models.TextField(_("Answer"))
    priority = models.IntegerField(
        _("Priority"),
        default=0,
        validators=[MinValueValidator(0)],
        help_text=_("Higher priority items appear first"),
    )
    is_active = models.BooleanField(_("Is Active"), default=True)

    def __str__(self):
        return f"FAQ for {self.course.title}: {self.question[:50]}..."

    class Meta:
        verbose_name = _("FAQ")
        verbose_name_plural = _("FAQs")
        ordering = ["-priority", "-created_at"]
        indexes = [
            models.Index(fields=["course"]),
            models.Index(fields=["priority"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["course", "is_active"]),
        ]


class Category(BaseModel):
    title = models.CharField(_("Title"), max_length=255)
    parent = models.ForeignKey(
        "self",
        verbose_name=_("Parent"),
        on_delete=models.CASCADE,
        related_name="children",
        null=True,
        blank=True,
    )
    is_active = models.BooleanField(_("Is Active"), default=True)
    slug = models.SlugField(_("Slug"), max_length=255, unique=True, blank=True)

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = _("Category")
        verbose_name_plural = _("Categories")
        ordering = ["title"]
        indexes = [
            models.Index(fields=["title"]),
            models.Index(fields=["parent"]),
            models.Index(fields=["is_active"]),
        ]
