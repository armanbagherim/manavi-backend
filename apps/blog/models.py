from django.contrib.contenttypes.fields import GenericRelation
from django.core.validators import FileExtensionValidator
from django.db import models
from django.utils.translation import gettext_lazy as _
from tinymce.models import HTMLField

from apps.account.models import User
from core.models import BaseModel


class Post(BaseModel):
    class PostStatus(models.TextChoices):
        DRAFT = "draft", _("Draft")
        ARCHIVE = "archive", _("Archive")
        PUBLISHED = "published", _("Published")

    title = models.CharField(max_length=255, verbose_name=_("Title"), db_index=True)
    sub_title = models.CharField(
        max_length=255, verbose_name=_("Sub Title"), db_index=True
    )
    description = HTMLField(verbose_name=_("Description"))
    author = models.ForeignKey(
        User, on_delete=models.CASCADE, verbose_name=_("Author"), related_name="posts"
    )
    image = models.FileField(
        upload_to="blog_images/",
        verbose_name=_("Image"),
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
    updated_at = models.DateTimeField(
        auto_now=True, verbose_name=_("Updated At"), db_index=True
    )
    is_active = models.BooleanField(
        default=True, verbose_name=_("Is Active"), db_index=True
    )
    category = models.ForeignKey(
        "Category",
        on_delete=models.CASCADE,
        verbose_name=_("Category"),
        related_name="posts",
    )
    tag_m2m = models.ManyToManyField(
        "Tag", verbose_name=_("Tags"), related_name="posts", blank=True
    )
    video = models.FileField(
        upload_to="blog_videos/", null=True, blank=True, verbose_name=_("Video")
    )
    slug = models.SlugField(max_length=255, unique=True, verbose_name=_("Slug"))
    status = models.CharField(
        max_length=20,
        choices=PostStatus.choices,
        default=PostStatus.DRAFT,
        verbose_name=_("Status"),
        db_index=True,
    )
    published_date = models.DateTimeField(
        null=True, blank=True, verbose_name=_("Published Date"), db_index=True
    )

    comments = GenericRelation("base.Comment")

    def save(self, *args, **kwargs):
        # Set published_date to created_at if not set and status is published
        if not self.published_date and self.status == self.PostStatus.PUBLISHED:
            if self.pk:  # If this is an update
                self.published_date = self.created_at
            else:  # If this is a new instance
                # For new instances, we'll set published_date after the first save
                super().save(*args, **kwargs)
                if not self.published_date:
                    self.published_date = self.created_at
                    super().save(update_fields=["published_date"])
                return
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = _("Post")
        verbose_name_plural = _("Posts")
        ordering = ["-published_date"]
        indexes = [
            models.Index(fields=["title"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["updated_at"]),
            models.Index(fields=["author", "is_active"]),
            models.Index(fields=["category", "is_active"]),
            models.Index(fields=["status"]),
            models.Index(fields=["published_date"]),
        ]


class Tag(BaseModel):
    title = models.CharField(
        max_length=255, verbose_name=_("Title"), db_index=True, unique=True
    )
    is_active = models.BooleanField(
        default=True, verbose_name=_("Is Active"), db_index=True
    )
    slug = models.SlugField(max_length=255, unique=True, verbose_name=_("Slug"))

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = _("Tag")
        verbose_name_plural = _("Tags")
        ordering = ["title"]
        indexes = [
            models.Index(fields=["title"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["created_at"]),
        ]


class Category(BaseModel):
    title = models.CharField(max_length=255, verbose_name=_("Title"), db_index=True)
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name=_("Parent"),
        related_name="children",
    )
    is_active = models.BooleanField(
        default=True, verbose_name=_("Is Active"), db_index=True
    )
    slug = models.SlugField(max_length=255, unique=True, verbose_name=_("Slug"))

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = _("Category")
        verbose_name_plural = _("Categories")
        ordering = ["title"]
        indexes = [
            models.Index(fields=["title"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["parent"]),
            models.Index(fields=["created_at"]),
        ]
