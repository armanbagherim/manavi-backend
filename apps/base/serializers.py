from django.contrib.contenttypes.models import ContentType
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers
from .public_names import public_name, public_user_name

from apps.account.serializers import UserSerializer
from apps.blog.models import Post
from apps.courses.models import Course
from apps.shop.models import Product

from .models import (
    FAQ,
    Banner,
    City,
    Comment,
    CommentReply,
    ContactUs,
    Favorite,
    Province,
    Shipping,
    UserReview,
)


class FavoriteSerializer(serializers.ModelSerializer):
    """Serializer for Favorite model with content object details."""

    content_type_name = serializers.CharField(
        source="content_type.model", read_only=True
    )
    content_object_title = serializers.SerializerMethodField()
    content_object_detail = serializers.SerializerMethodField()

    class Meta:
        model = Favorite
        fields = [
            "id",
            "content_type",
            "content_type_name",
            "object_id",
            "content_object_title",
            "content_object_detail",
            "is_favorited",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "content_type_name",
            "content_object_title",
            "content_object_detail",
            "created_at",
        ]

    def get_content_object_title(self, obj):
        """Get the title of the favorited object."""
        try:
            content_obj = obj.content_object
            if hasattr(content_obj, "title"):
                return content_obj.title
            elif hasattr(content_obj, "name"):
                return content_obj.name
            else:
                return str(content_obj)
        except Exception:
            return f"Object {obj.object_id} (deleted)"

    def get_content_object_detail(self, obj):
        """Get detailed information about the favorited object."""
        try:
            content_obj = obj.content_object
            detail = {
                "id": content_obj.id,
                "title": getattr(content_obj, "title", str(content_obj)),
            }

            # Add type-specific fields
            if hasattr(content_obj, "sub_title"):
                detail["sub_title"] = content_obj.sub_title
            if hasattr(content_obj, "description"):
                detail["description"] = content_obj.description
            if hasattr(content_obj, "image"):
                detail["image"] = (
                    self.context["request"].build_absolute_uri(content_obj.image.url)
                    if content_obj.image
                    else None
                )
            if hasattr(content_obj, "price"):
                detail["price"] = content_obj.price
            if hasattr(content_obj, "slug"):
                detail["slug"] = content_obj.slug
            if hasattr(content_obj, "author"):
                detail["author"] = {
                    "id": content_obj.author.id,
                    "full_name": content_obj.author.full_name,
                    "email": content_obj.author.email,
                }

            return detail
        except Exception:
            return {
                "id": obj.object_id,
                "title": f"Object {obj.object_id} (deleted)",
                "error": "Object not found",
            }


class ContactUsSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactUs
        fields = ["full_name", "email", "message", "created_at"]
        read_only_fields = ["created_at"]


class ProvinceSerializer(serializers.ModelSerializer):
    """Serializer for Province model."""

    class Meta:
        model = Province
        fields = ["id", "title"]


class CitySerializer(serializers.ModelSerializer):
    """Serializer for City model."""

    province = ProvinceSerializer(read_only=True)

    class Meta:
        model = City
        fields = ["id", "title", "province"]


class ShippingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shipping
        fields = ["id", "title", "sub_title", "price", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]


class FAQSerializer(serializers.ModelSerializer):
    class Meta:
        model = FAQ
        fields = ["id", "question", "answer", "priority", "created_at"]
        read_only_fields = ["id", "created_at"]


class UserReviewSerializer(serializers.ModelSerializer):
    alias = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()
    author_name = serializers.SerializerMethodField()
    course_title = serializers.SerializerMethodField()
    learning_path_name = serializers.SerializerMethodField()

    def get_image_url(self, obj):
        if not obj.image:
            return None
        request = self.context.get("request")
        url = obj.image.url
        return request.build_absolute_uri(url) if request else url

    def get_alias(self, obj):
        return public_name(obj.alias, "") or None

    def get_author_name(self, obj):
        return public_name(obj.alias, "") or public_user_name(obj.uploaded_by)

    def get_course_title(self, obj):
        return obj.course.title if obj.course_id else None

    def get_learning_path_name(self, obj):
        return getattr(obj.learning_path, "name", None) if obj.learning_path_id else None

    class Meta:
        model = UserReview
        fields = [
            "id",
            "title",
            "description",
            "image",
            "image_url",
            "alias",
            "author_name",
            "course",
            "course_title",
            "learning_path",
            "learning_path_name",
            "status",
            "video",
            "voice",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "image_url",
            "author_name",
            "course_title",
            "learning_path_name",
            "status",
            "created_at",
        ]


class BannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Banner
        fields = [
            "id",
            "image",
            "video",
            "content",
            "url",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class CommentModelSerializer(serializers.ModelSerializer):
    user_full_name = serializers.SerializerMethodField()
    likes_count = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()

    def get_user_full_name(self, obj):
        return public_name(obj.user.full_name)

    def get_likes_count(self, obj):
        return obj.likes.count()

    def get_is_liked(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False
        return obj.likes.filter(user=request.user).exists()

    class Meta:
        model = Comment
        fields = [
            "id",
            "content",
            "answer",
            "user_full_name",
            "likes_count",
            "is_liked",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "user_full_name",
            "likes_count",
            "is_liked",
            "status",
            "created_at",
            "updated_at",
        ]


class CommentCreateSerializer(serializers.Serializer):
    content = serializers.CharField(required=True)
    content_type = serializers.ChoiceField(
        required=True, choices=["course", "post", "product"]
    )
    object_id = serializers.IntegerField(required=True)

    def create(self, validated_data):
        content_type = validated_data.pop("content_type")

        mapper = {
            "course": Course,
            "post": Post,
            "product": Product,
        }

        content_type = ContentType.objects.get_for_model(mapper[content_type])
        entity = Comment.objects.create(
            **validated_data,
            user=self.context["request"].user,
            content_type=content_type,
            status=Comment.Status.PENDING,
        )
        return entity


class CommentReplySerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()

    def get_user_name(self, obj):
        return public_name(obj.user.full_name)

    class Meta:
        model = CommentReply
        fields = [
            "id",
            "user_name",
            "content",
            "is_approved",
            "created_at",
        ]
        read_only_fields = ["id", "user_name", "is_approved", "created_at"]


class CommentReplyCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CommentReply
        fields = ["content"]

    def validate_content(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError(_("Content must not be empty."))
        return value
