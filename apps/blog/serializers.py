from django.contrib.contenttypes.models import ContentType
from django_filters import rest_framework as filters
from rest_framework import serializers

from apps.base.models import Favorite

from .models import Category, Post, Tag


class HTMLField(serializers.CharField):
    """
    Custom field that preserves HTML markup from CKEditor fields.
    """

    def to_representation(self, value):
        if value is None:
            return None
        return str(value)


class CategorySerializer(serializers.ModelSerializer):
    """
    Serializer for post categories
    """

    posts_count = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ["id", "title", "slug", "is_active", "posts_count"]
        read_only_fields = ["id", "posts_count"]
        ref_name = "BlogCategory"

    def get_posts_count(self, obj):
        """Return count of active posts in this category"""
        return obj.posts.filter(is_active=True).count()


class TagSerializer(serializers.ModelSerializer):
    """
    Serializer for post tags
    """

    posts_count = serializers.SerializerMethodField()

    class Meta:
        model = Tag
        fields = ["id", "title", "slug", "is_active", "posts_count"]
        read_only_fields = ["id", "posts_count"]

    def get_posts_count(self, obj):
        """Return count of active posts with this tag"""
        return obj.posts.filter(is_active=True).count()


class AuthorSerializer(serializers.ModelSerializer):
    """
    Serializer for post authors
    """

    class Meta:
        model = Post._meta.get_field("author").related_model
        fields = ["id", "username", "first_name", "last_name"]


class PostListSerializer(serializers.ModelSerializer):
    """
    Serializer for post list view - returns minimal post information
    """

    author = AuthorSerializer(read_only=True)
    image_url = serializers.SerializerMethodField()
    is_favorite = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = ["id", "title", "sub_title", "slug", "image_url", "author", "published_date", "is_favorite"]

    def get_image_url(self, obj):
        """Return full URL for post image"""
        if obj.image:
            request = self.context.get("request")
            if request:
                return request.build_absolute_uri(obj.image.url)
            return obj.image.url
        return None

    def get_is_favorite(self, obj):
        """
        Check if the current user has favorited this post.
        Returns:
        - None: if user is not authenticated
        - True: if user has favorited the post
        - False: if user hasn't favorited the post
        """
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None

        # Use the new unified Favorite model
        content_type = ContentType.objects.get_for_model(Post)
        return Favorite.objects.filter(
            user=request.user, content_type=content_type, object_id=obj.id, is_favorited=True
        ).exists()


class PostDetailSerializer(serializers.ModelSerializer):
    """
    Serializer for post detail view - returns complete post information
    """

    author = AuthorSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    tags = TagSerializer(source="tag_m2m", many=True, read_only=True)
    image_url = serializers.SerializerMethodField()
    description = HTMLField(read_only=True)
    is_favorite = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = [
            "id",
            "title",
            "sub_title",
            "description",
            "author",
            "category",
            "tags",
            "image_url",
            "published_date",
            "updated_at",
            "slug",
            "is_favorite",
        ]

    def get_image_url(self, obj):
        """Return full URL for post image"""
        if obj.image:
            request = self.context.get("request")
            if request:
                return request.build_absolute_uri(obj.image.url)
            return obj.image.url
        return None

    def get_is_favorite(self, obj):
        """
        Check if the current user has favorited this post.
        Returns:
        - None: if user is not authenticated
        - True: if user has favorited the post
        - False: if user hasn't favorited the post
        """
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None

        # Use the new unified Favorite model
        content_type = ContentType.objects.get_for_model(Post)
        return Favorite.objects.filter(
            user=request.user, content_type=content_type, object_id=obj.id, is_favorited=True
        ).exists()


class PostFilter(filters.FilterSet):
    """
    Filter set for post list view
    """

    author = filters.NumberFilter(field_name="author__id", help_text="Filter by author ID")
    category = filters.BaseInFilter(
        field_name="category__id", help_text="Filter by category IDs (comma-separated). Uses OR logic between categories."
    )
    tags = filters.BaseInFilter(
        field_name="tag_m2m__id", help_text="Filter by tag IDs (comma-separated). Uses OR logic between tags."
    )

    class Meta:
        model = Post
        fields = ["author", "category", "tags"]

    def filter_queryset(self, queryset):
        """
        Custom filter logic:
        - Multiple categories: OR logic (posts in ANY of the selected categories)
        - Multiple tags: OR logic (posts with ANY of the selected tags)
        - Categories AND tags: AND logic (posts must match category AND tag criteria)
        """
        queryset = super().filter_queryset(queryset)

        # Get the filter values
        category_ids = (
            self.data.getlist("category")
            if hasattr(self.data, "getlist")
            else self.data.get("category", "").split(",")
            if self.data.get("category")
            else []
        )
        tag_ids = (
            self.data.getlist("tags")
            if hasattr(self.data, "getlist")
            else self.data.get("tags", "").split(",")
            if self.data.get("tags")
            else []
        )

        # Clean up the lists (remove empty strings)
        category_ids = [cid.strip() for cid in category_ids if cid.strip()]
        tag_ids = [tid.strip() for tid in tag_ids if tid.strip()]

        # Apply category filter (OR logic)
        if category_ids:
            from django.db.models import Q

            category_q = Q()
            for cid in category_ids:
                try:
                    category_q |= Q(category__id=int(cid))
                except (ValueError, TypeError):
                    continue
            queryset = queryset.filter(category_q)

        # Apply tag filter (OR logic)
        if tag_ids:
            from django.db.models import Q

            tag_q = Q()
            for tid in tag_ids:
                try:
                    tag_q |= Q(tag_m2m__id=int(tid))
                except (ValueError, TypeError):
                    continue
            queryset = queryset.filter(tag_q)

        return queryset.distinct()
