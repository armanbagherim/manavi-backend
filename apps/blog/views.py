from django.db.models import Case, Q, When
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics, status
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response

from .models import Category, Post, Tag
from .serializers import CategorySerializer, PostDetailSerializer, PostFilter, PostListSerializer, TagSerializer


class PostListView(generics.ListAPIView):
    """
    List all active posts with filtering capabilities
    """

    serializer_class = PostListSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = PostFilter
    search_fields = ["title", "sub_title", "description"]
    ordering_fields = ["title", "published_date", "updated_at"]
    ordering = ["-published_date"]

    @swagger_auto_schema(
        responses={200: PostListSerializer(many=True)},
        tags=["Blog"],
        operation_description="""
        Get list of active blog posts with comprehensive filtering and ordering options.

        **Filtering Logic:**
        - Multiple categories: OR logic (posts in ANY of the selected categories)
        - Multiple tags: OR logic (posts with ANY of the selected tags)
        - Categories AND tags: AND logic (posts must match both category and tag criteria)
        """,
        manual_parameters=[
            openapi.Parameter(
                name="category",
                in_=openapi.IN_QUERY,
                description="Filter by category IDs (comma-separated). Example: 1,2,3",
                type=openapi.TYPE_STRING,
                required=False,
            ),
            openapi.Parameter(
                name="tags",
                in_=openapi.IN_QUERY,
                description="Filter by tag IDs (comma-separated). Example: 1,2,3",
                type=openapi.TYPE_STRING,
                required=False,
            ),
            openapi.Parameter(
                name="author",
                in_=openapi.IN_QUERY,
                description="Filter by author ID",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
            openapi.Parameter(
                name="published_date_after",
                in_=openapi.IN_QUERY,
                description="Filter posts published after this date (format: YYYY-MM-DD)",
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=False,
            ),
            openapi.Parameter(
                name="published_date_before",
                in_=openapi.IN_QUERY,
                description="Filter posts published before this date (format: YYYY-MM-DD)",
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_DATE,
                required=False,
            ),
            openapi.Parameter(
                name="search",
                in_=openapi.IN_QUERY,
                description="Search in title, subtitle, and content",
                type=openapi.TYPE_STRING,
                required=False,
            ),
            openapi.Parameter(
                name="ordering",
                in_=openapi.IN_QUERY,
                description="Order results by field (prefix with '-' for descending). Options: title, published_date, updated_at",
                type=openapi.TYPE_STRING,
                enum=[
                    "title",
                    "-title",
                    "published_date",
                    "-published_date",
                    "updated_at",
                    "-updated_at",
                ],
                required=False,
            ),
        ],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return (
            Post.objects.filter(is_active=True, status=Post.PostStatus.PUBLISHED)
            .filter(Q(published_date__isnull=False) & Q(published_date__lte=timezone.now()))
            .select_related("author", "category")
            .prefetch_related("tag_m2m")
            .order_by("-published_date")
        )


class RelatedPostsView(generics.ListAPIView):
    """
    API endpoint for getting related posts for a specific post.
    Shows last 5 posts from the same category and tags, excluding the current post.
    """

    serializer_class = PostListSerializer

    @swagger_auto_schema(
        responses={200: PostListSerializer(many=True)},
        tags=["Blog"],
        operation_description="""
        Get related posts for a specific post.

        **Logic:**
        - Prioritizes posts from same category and tags
        - If not enough posts from same category/tags, fills with other posts
        - Excludes current post from results
        - Returns up to 5 related posts

        **Use Cases:**
        - "You might also like" section on post detail page
        - Related posts sidebar
        """,
        manual_parameters=[
            openapi.Parameter(
                name="post_id",
                in_=openapi.IN_PATH,
                description="Post ID to find related posts for",
                type=openapi.TYPE_INTEGER,
                required=True,
            )
        ],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        """
        Get related posts based on category and tags, or return last 5 posts.
        If category/tags have less than 5 posts, fill with posts from other categories.
        """
        post_id = self.kwargs.get("post_id")

        try:
            current_post = (
                Post.objects.filter(id=post_id, is_active=True, status=Post.PostStatus.PUBLISHED)
                .filter(Q(published_date__isnull=False) & Q(published_date__lte=timezone.now()))
                .get()
            )
        except Post.DoesNotExist:
            return Post.objects.none()

        # Start with active published posts, excluding the current post
        queryset = (
            Post.objects.filter(is_active=True, status=Post.PostStatus.PUBLISHED)
            .filter(Q(published_date__isnull=False) & Q(published_date__lte=timezone.now()))
            .exclude(id=post_id)
        )

        # Get posts with same category and tags
        same_category_posts = queryset.filter(category=current_post.category).order_by("-published_date")

        # Get posts with same tags
        same_tags_posts = queryset.filter(tag_m2m__in=current_post.tag_m2m.all()).order_by("-published_date")

        # Combine and deduplicate posts from same category and tags
        related_posts = list(same_category_posts) + list(same_tags_posts)

        # Remove duplicates while preserving order
        seen_ids = set()
        unique_related_posts = []
        for post in related_posts:
            if post.id not in seen_ids:
                unique_related_posts.append(post)
                seen_ids.add(post.id)

        # If we have 5 or more related posts, return first 5
        if len(unique_related_posts) >= 5:
            queryset = unique_related_posts[:5]
        else:
            # Get remaining posts from other categories to fill up to 5
            other_posts = queryset.exclude(id__in=[post.id for post in unique_related_posts]).order_by("-published_date")

            remaining_needed = 5 - len(unique_related_posts)

            # Combine related posts with other posts
            queryset = unique_related_posts + list(other_posts[:remaining_needed])

        # If queryset is a list (from combining), convert back to queryset for optimization
        if isinstance(queryset, list):
            # Get the IDs and create a new queryset
            post_ids = [post.id for post in queryset]
            queryset = Post.objects.filter(id__in=post_ids).select_related("author", "category").prefetch_related("tag_m2m")

            # Preserve the order
            preserved = Case(*[When(pk=pk, then=pos) for pos, pk in enumerate(post_ids)])
            queryset = queryset.order_by(preserved)

        return queryset


class PostDetailView(generics.RetrieveAPIView):
    """
    Retrieve a single post by ID
    """

    serializer_class = PostDetailSerializer
    lookup_field = "id"
    lookup_url_kwarg = "id"

    @swagger_auto_schema(tags=["Blog"])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return (
            Post.objects.filter(is_active=True, status=Post.PostStatus.PUBLISHED)
            .filter(Q(published_date__isnull=False) & Q(published_date__lte=timezone.now()))
            .select_related("author", "category")
            .prefetch_related("tag_m2m")
        )


class CategoryListView(generics.ListAPIView):
    """
    List all active categories
    """

    serializer_class = CategorySerializer
    filter_backends = [OrderingFilter, SearchFilter]
    ordering_fields = ["title"]
    ordering = ["title"]
    search_fields = ["title"]

    @swagger_auto_schema(
        responses={200: CategorySerializer(many=True)},
        tags=["Blog"],
        operation_description="""
        Get list of active blog categories with search and ordering options.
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
                description="Order results by field (prefix with '-' for descending). Options: title",
                type=openapi.TYPE_STRING,
                enum=["title", "-title"],
                required=False,
            ),
        ],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return Category.objects.filter(is_active=True).select_related("parent").order_by("title")


class TagListView(generics.ListAPIView):
    """
    List all active tags
    """

    serializer_class = TagSerializer
    filter_backends = [OrderingFilter, SearchFilter]
    ordering_fields = ["title"]
    ordering = ["title"]
    search_fields = ["title"]

    @swagger_auto_schema(
        responses={200: TagSerializer(many=True)},
        tags=["Blog"],
        operation_description="""
        Get list of active blog tags with search and ordering options.
        """,
        manual_parameters=[
            openapi.Parameter(
                name="search",
                in_=openapi.IN_QUERY,
                description="Search in tag title",
                type=openapi.TYPE_STRING,
                required=False,
            ),
            openapi.Parameter(
                name="ordering",
                in_=openapi.IN_QUERY,
                description="Order results by field (prefix with '-' for descending). Options: title",
                type=openapi.TYPE_STRING,
                enum=["title", "-title"],
                required=False,
            ),
        ],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return Tag.objects.filter(is_active=True).order_by("title")
