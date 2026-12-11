from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.utils.translation import gettext_lazy as _
from tinymce.models import HTMLField

from core.models import BaseModel

# some Base models that other models may needs them ...


class Favorite(BaseModel):
    """
    Unified favorite model that can handle favorites for any content type
    (courses, blog posts, shop products, etc.)
    """

    user = models.ForeignKey(
        "account.User",
        verbose_name=_("User"),
        on_delete=models.CASCADE,
        related_name="favorites",
    )

    # Generic foreign key to any model
    content_type = models.ForeignKey(
        ContentType, on_delete=models.CASCADE, verbose_name=_("Content Type")
    )
    object_id = models.PositiveIntegerField(verbose_name=_("Object ID"))
    content_object = GenericForeignKey("content_type", "object_id")

    is_favorited = models.BooleanField(_("Is Favorited"), default=True)

    def __str__(self):
        return (
            f"Favorite - User: {self.user}, {self.content_type.model}: {self.object_id}"
        )

    class Meta:
        verbose_name = _("Favorite")
        verbose_name_plural = _("Favorites")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user"]),
            models.Index(fields=["content_type"]),
            models.Index(fields=["object_id"]),
            models.Index(fields=["is_favorited"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["user", "content_type"]),
            models.Index(fields=["user", "is_favorited"]),
        ]
        unique_together = ["user", "content_type", "object_id"]


class ContactUs(BaseModel):
    full_name = models.CharField(max_length=255, verbose_name=_("Full Name"))
    email = models.EmailField(verbose_name=_("Email"), db_index=True)
    message = models.TextField(verbose_name=_("Message"))
    response = models.TextField(verbose_name=_("Response"), blank=True, null=True)
    responded_at = models.DateTimeField(
        verbose_name=_("Responded At"), blank=True, null=True, auto_now_add=True
    )
    responded_by = models.ForeignKey(
        "account.User",
        verbose_name=_("Responded By"),
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name="contactus_responses",
    )

    class Meta:
        verbose_name = _("Contact Us")
        verbose_name_plural = _("Contact Us")
        indexes = [
            models.Index(fields=["email"]),
        ]

    def __str__(self):
        return f"{self.full_name} <{self.email}>"


class Province(BaseModel):
    title = models.CharField(max_length=255, verbose_name=_("Title"))

    class Meta:
        verbose_name = _("Province")
        verbose_name_plural = _("Provinces")
        ordering = ["title"]

    def __str__(self):
        return self.title


class City(BaseModel):
    title = models.CharField(max_length=255, verbose_name=_("Title"))
    province = models.ForeignKey(
        Province,
        verbose_name=_("Province"),
        on_delete=models.CASCADE,
        related_name="cities",
    )

    class Meta:
        verbose_name = _("City")
        verbose_name_plural = _("Cities")
        ordering = ["province", "title"]

    def __str__(self):
        return f"{self.title} - {self.province.title}"


class Shipping(BaseModel):
    title = models.CharField(max_length=255, verbose_name=_("Title"))
    sub_title = models.CharField(
        max_length=255, verbose_name=_("Sub Title"), blank=True
    )
    price = models.IntegerField(verbose_name=_("Price"), default=0)
    is_active = models.BooleanField(
        verbose_name=_("Is Active"), default=True, db_index=True
    )

    class Meta:
        verbose_name = _("Shipping")
        verbose_name_plural = _("Shipping")
        ordering = ["price", "title"]
        indexes = [
            models.Index(fields=["is_active"]),
            models.Index(fields=["price"]),
        ]

    def __str__(self):
        return f"{self.title} - {self.price} تومان"


class FAQ(BaseModel):
    question = models.CharField(max_length=500, verbose_name=_("Question"))
    answer = models.TextField(verbose_name=_("Answer"))
    priority = models.IntegerField(
        verbose_name=_("Priority"),
        default=0,
        help_text=_("Higher priority items appear first"),
    )
    is_active = models.BooleanField(
        verbose_name=_("Is Active"), default=True, db_index=True
    )

    class Meta:
        verbose_name = _("FAQ")
        verbose_name_plural = _("FAQs")
        ordering = ["priority", "-created_at"]
        indexes = [
            models.Index(fields=["priority"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"{self.question[:50]}..."


class UserReview(BaseModel):
    class Status(models.TextChoices):
        APPROVED = "approved", _("Approved")
        PENDING = "pending", _("Pending")
        REJECTED = "rejected", _("Rejected")

    title = models.CharField(max_length=255, verbose_name=_("Title"))
    description = models.TextField(verbose_name=_("Description"))
    image = models.ImageField(
        upload_to="base/user-review/image/",
        verbose_name=_("Image"),
        null=True,
        blank=True,
    )
    alias = models.CharField(
        max_length=255, verbose_name=_("Alias"), blank=True, default=""
    )
    status = models.CharField(
        verbose_name=_("Status"),
        max_length=16,
        choices=Status.choices,
        default=Status.APPROVED,
        db_index=True,
    )
    course = models.ForeignKey(
        "courses.Course",
        verbose_name=_("Course"),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="user_reviews",
    )
    learning_path = models.ForeignKey(
        "courses.LearningPath",
        verbose_name=_("Learning Path"),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="user_reviews",
    )
    video = models.FileField(
        upload_to="base/user-review/video/",
        verbose_name=_("Video"),
        null=True,
        blank=True,
    )
    voice = models.FileField(
        upload_to="base/user-review/voice/",
        verbose_name=_("Voice"),
        null=True,
        blank=True,
    )

    uploaded_by = models.ForeignKey(
        "account.User",
        verbose_name=_("Uploaded By"),
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    updated_at = models.DateTimeField(
        verbose_name=_("Updated At"), auto_now=True, null=True, blank=True
    )

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()
        if self.video and self.voice:
            raise ValidationError(
                {
                    "video": _("Only one of video or voice must be provided."),
                    "voice": _("Only one of video or voice must be provided."),
                }
            )


class Banner(BaseModel):
    image = models.FileField(
        upload_to="base/banner/image/",
        verbose_name=_("Image"),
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
    video = models.FileField(
        upload_to="base/banner/video/",
        verbose_name=_("Video"),
        null=True,
        blank=True,
    )
    url = models.URLField(
        verbose_name=_("URL"),
        null=True,
        blank=True,
    )
    content = HTMLField(
        verbose_name=_("Content"),
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = _("Banner")
        verbose_name_plural = _("Banners")
        ordering = ["-created_at"]

    def __str__(self):
        return f"Banner #{self.pk or 'unsaved'}"

    def clean(self):
        super().clean()

        image_provided = bool(self.image)
        video_provided = bool(self.video)
        url_provided = bool(self.url)

        # Rule 1: Either image or video must be provided
        if not image_provided and not video_provided:
            raise ValidationError(
                {
                    "image": _("Either image or video must be provided."),
                    "video": _("Either image or video must be provided."),
                }
            )

        # Rule 2: URL can only be filled when image is selected
        if url_provided and not image_provided:
            raise ValidationError(
                {
                    "url": _("URL can only be provided when an image is selected."),
                }
            )


class Comment(BaseModel):
    class Status(models.TextChoices):
        APPROVED = "approved", _("Approved")
        PENDING = "pending", _("Pending")
        REJECTED = "rejected", _("Rejected")

    content = models.TextField(verbose_name=_("Content"))
    answer = models.TextField(verbose_name=_("Answer"), blank=True, null=True)

    user = models.ForeignKey(
        "account.User",
        verbose_name=_("User"),
        on_delete=models.CASCADE,
        related_name="comments",
    )

    # Generic relation to any model
    content_type = models.ForeignKey(
        ContentType, on_delete=models.CASCADE, verbose_name=_("Content Type")
    )
    object_id = models.PositiveIntegerField(verbose_name=_("Object ID"))
    content_object = GenericForeignKey("content_type", "object_id")

    # Update tracking
    updated_at = models.DateTimeField(
        verbose_name=_("Updated At"), auto_now=True, null=True, blank=True
    )
    updated_by = models.ForeignKey(
        "account.User",
        verbose_name=_("Updated By"),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_comments",
    )

    status = models.CharField(
        verbose_name=_("Status"),
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )

    class Meta:
        verbose_name = _("Comment")
        verbose_name_plural = _("Comments")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user"]),
            models.Index(fields=["content_type"]),
            models.Index(fields=["object_id"]),
            models.Index(fields=["status"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"{self.user} - {self.content[:30]}"


class CommentLike(BaseModel):
    user = models.ForeignKey(
        "account.User",
        verbose_name=_("User"),
        on_delete=models.CASCADE,
        related_name="comment_likes",
    )
    comment = models.ForeignKey(
        Comment,
        verbose_name=_("Comment"),
        on_delete=models.CASCADE,
        related_name="likes",
    )

    class Meta:
        verbose_name = _("Comment Like")
        verbose_name_plural = _("Comment Likes")
        ordering = ["-created_at"]
        unique_together = ["user", "comment"]
        indexes = [
            models.Index(fields=["user"]),
            models.Index(fields=["comment"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"{self.user} likes comment #{self.comment_id}"


class CommentReply(BaseModel):
    user = models.ForeignKey(
        "account.User",
        verbose_name=_("User"),
        on_delete=models.CASCADE,
        related_name="comment_replies",
    )
    comment = models.ForeignKey(
        Comment,
        verbose_name=_("Comment"),
        on_delete=models.CASCADE,
        related_name="replies",
    )
    content = models.TextField(verbose_name=_("Content"))
    is_approved = models.BooleanField(
        verbose_name=_("Is Approved"), default=True, db_index=True
    )
    updated_at = models.DateTimeField(
        verbose_name=_("Updated At"), auto_now=True, null=True, blank=True
    )
    updated_by = models.ForeignKey(
        "account.User",
        verbose_name=_("Updated By"),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_comment_replies",
    )

    class Meta:
        verbose_name = _("Comment Reply")
        verbose_name_plural = _("Comment Replies")
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["user"]),
            models.Index(fields=["comment"]),
            models.Index(fields=["is_approved"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"{self.user} - {self.content[:30]}"
