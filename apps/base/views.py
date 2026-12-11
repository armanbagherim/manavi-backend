from django.contrib.contenttypes.models import ContentType
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils.translation import gettext_lazy as _
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics, mixins, status, viewsets
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from apps.blog.models import Post
from apps.courses.models import Course
from apps.shop.models import Product

from .models import (
    FAQ,
    City,
    Comment,
    CommentLike,
    CommentReply,
    Favorite,
    Province,
    Shipping,
)
from .serializers import (
    CitySerializer,
    CommentCreateSerializer,
    CommentModelSerializer,
    CommentReplyCreateSerializer,
    CommentReplySerializer,
    ContactUsSerializer,
    FAQSerializer,
    ProvinceSerializer,
    ShippingSerializer,
)


class ContactUsCreateAPIView(generics.CreateAPIView):
    serializer_class = ContactUsSerializer
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        request_body=ContactUsSerializer,
        responses={
            201: openapi.Response(
                description="Contact message created successfully",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "full_name": openapi.Schema(
                            type=openapi.TYPE_STRING, description="Full name"
                        ),
                        "email": openapi.Schema(
                            type=openapi.TYPE_STRING, description="Email address"
                        ),
                        "message": openapi.Schema(
                            type=openapi.TYPE_STRING, description="Message content"
                        ),
                        "created_at": openapi.Schema(
                            type=openapi.TYPE_STRING,
                            format=openapi.FORMAT_DATETIME,
                            description="Creation date",
                        ),
                    },
                ),
            ),
        },
        tags=["Base"],
        operation_description="Create a new contact us message",
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class ProvinceViewSet(generics.ListAPIView):
    serializer_class = ProvinceSerializer
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                "search",
                openapi.IN_QUERY,
                description="Search provinces by title (case-insensitive)",
                type=openapi.TYPE_STRING,
                required=False,
            ),
        ],
        responses={
            200: openapi.Response(
                description="List of provinces",
                schema=openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            "id": openapi.Schema(
                                type=openapi.TYPE_INTEGER, description="Province ID"
                            ),
                            "title": openapi.Schema(
                                type=openapi.TYPE_STRING, description="Province title"
                            ),
                        },
                    ),
                ),
            ),
        },
        tags=["Base"],
        operation_description="""
        Get list of provinces with optional search functionality.

        **Query Parameters:**
        - search (optional): Search provinces by title (case-insensitive partial match)

        **Examples:**
        - GET /api/base/provinces/ - Returns all provinces
        - GET /api/base/provinces/?search=تهران - Returns provinces containing "تهران"
        - GET /api/base/provinces/?search=آذربایجان - Returns provinces containing "آذربایجان"
        """,
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        queryset = Province.objects.all()

        # Add search functionality
        search_query = self.request.query_params.get("search")
        if search_query:
            queryset = queryset.filter(title__icontains=search_query)

        return queryset.order_by("title")


class CityViewSet(generics.ListAPIView):
    serializer_class = CitySerializer
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                "province",
                openapi.IN_QUERY,
                description="Filter cities by province ID",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
            openapi.Parameter(
                "search",
                openapi.IN_QUERY,
                description="Search cities by title (case-insensitive)",
                type=openapi.TYPE_STRING,
                required=False,
            ),
        ],
        responses={
            200: openapi.Response(
                description="List of cities",
                schema=openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            "id": openapi.Schema(
                                type=openapi.TYPE_INTEGER, description="City ID"
                            ),
                            "title": openapi.Schema(
                                type=openapi.TYPE_STRING, description="City title"
                            ),
                            "province": openapi.Schema(
                                type=openapi.TYPE_OBJECT,
                                properties={
                                    "id": openapi.Schema(
                                        type=openapi.TYPE_INTEGER,
                                        description="Province ID",
                                    ),
                                    "title": openapi.Schema(
                                        type=openapi.TYPE_STRING,
                                        description="Province title",
                                    ),
                                },
                                description="Province information",
                            ),
                        },
                    ),
                ),
            ),
        },
        tags=["Base"],
        operation_description="""
        Get list of cities with optional province filtering and search functionality.

        **Query Parameters:**
        - province (optional): Filter cities by province ID
        - search (optional): Search cities by title (case-insensitive partial match)

        **Examples:**
        - GET /api/base/cities/ - Returns all cities
        - GET /api/base/cities/?province=1 - Returns cities in province ID 1
        - GET /api/base/cities/?search=تهران - Returns cities containing "تهران"
        - GET /api/base/cities/?province=1&search=ارومیه - Returns cities in province 1 containing "ارومیه"
        """,
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        queryset = City.objects.select_related("province").all()

        # Filter by province if provided
        province_id = self.request.query_params.get("province")
        if province_id:
            queryset = queryset.filter(province_id=province_id)

        # Add search functionality
        search_query = self.request.query_params.get("search")
        if search_query:
            queryset = queryset.filter(title__icontains=search_query)

        return queryset.order_by("province__title", "title")


class ShippingListView(generics.ListAPIView):
    serializer_class = ShippingSerializer
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        responses={
            200: openapi.Response(
                description="List of active shipping options",
                schema=openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            "id": openapi.Schema(
                                type=openapi.TYPE_INTEGER,
                                description="Shipping option ID",
                            ),
                            "title": openapi.Schema(
                                type=openapi.TYPE_STRING, description="Shipping title"
                            ),
                            "sub_title": openapi.Schema(
                                type=openapi.TYPE_STRING,
                                description="Shipping sub title",
                            ),
                            "price": openapi.Schema(
                                type=openapi.TYPE_INTEGER, description="Shipping price"
                            ),
                            "is_active": openapi.Schema(
                                type=openapi.TYPE_BOOLEAN, description="Is active"
                            ),
                            "created_at": openapi.Schema(
                                type=openapi.TYPE_STRING,
                                format=openapi.FORMAT_DATETIME,
                                description="Creation date",
                            ),
                        },
                    ),
                ),
            ),
        },
        tags=["Base"],
        operation_description="Get list of active shipping options ordered by price",
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return Shipping.objects.filter(is_active=True).order_by("price", "title")


class FAQListView(generics.ListAPIView):
    serializer_class = FAQSerializer
    permission_classes = [AllowAny]
    pagination_class = None

    @swagger_auto_schema(
        responses={
            200: openapi.Response(
                description="List of active FAQs",
                schema=openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            "id": openapi.Schema(
                                type=openapi.TYPE_INTEGER, description="FAQ ID"
                            ),
                            "question": openapi.Schema(
                                type=openapi.TYPE_STRING, description="FAQ question"
                            ),
                            "answer": openapi.Schema(
                                type=openapi.TYPE_STRING, description="FAQ answer"
                            ),
                            "priority": openapi.Schema(
                                type=openapi.TYPE_INTEGER, description="FAQ priority"
                            ),
                            "created_at": openapi.Schema(
                                type=openapi.TYPE_STRING,
                                format=openapi.FORMAT_DATETIME,
                                description="Creation date",
                            ),
                        },
                    ),
                ),
            ),
        },
        tags=["Base"],
        operation_description="Get list of active FAQs ordered by priority and creation date",
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return FAQ.objects.filter(is_active=True).order_by("-priority", "-created_at")


class CommentsPagination(PageNumberPagination):
    page_size = 7
    page_size_query_param = "page_size"
    max_page_size = 50


class CommentsViewSet(
    viewsets.GenericViewSet, mixins.ListModelMixin, mixins.CreateModelMixin
):
    serializer_class = CommentModelSerializer
    pagination_class = CommentsPagination

    def get_serializer_class(self):
        if self.action == "create":
            return CommentCreateSerializer
        return CommentModelSerializer

    def get_permissions(self):
        if self.action == "list":
            return [AllowAny()]
        return [IsAuthenticated()]

    def get_queryset(self):

        object_id = self.request.query_params.get("object_id")
        ct_name = self.request.query_params.get("content_type")

        mapper = {
            "course": Course,
            "post": Post,
            "product": Product,
        }

        if not object_id or not ct_name:
            return Comment.objects.none()

        content_type = ContentType.objects.get_for_model(mapper[ct_name])
        base_qs = Comment.objects.select_related(
            "user", "content_type", "updated_by"
        ).filter(content_type=content_type, object_id=object_id)

        visibility_filter = Q(status=Comment.Status.APPROVED)
        if self.request.user.is_authenticated:
            visibility_filter = visibility_filter | Q(user=self.request.user)

        qs = base_qs.filter(visibility_filter).order_by("-created_at")

        return qs

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                "content_type",
                openapi.IN_QUERY,
                description="Filter by content type. One of: course, post, product",
                type=openapi.TYPE_STRING,
                enum=["course", "post", "product"],
                required=True,
            ),
            openapi.Parameter(
                "object_id",
                openapi.IN_QUERY,
                description="Filter by object id",
                type=openapi.TYPE_INTEGER,
                required=True,
            ),
        ],
        responses={200: openapi.Response(description="List of comments")},
        tags=["Comments"],
        operation_description="List comments filtered by content_type (course/post/product) and optionally by object_id/parent.",
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        entity = serializer.save()
        output_serializer = CommentModelSerializer(entity)
        return Response(output_serializer.data, status=status.HTTP_201_CREATED)


class ToggleFavoriteView(generics.GenericAPIView):
    """
    Unified API endpoint for toggling favorite status of any content type.

    This endpoint allows users to add or remove favorites for courses, blog posts, and products
    using a single unified API. The same endpoint is used for both adding and removing favorites.

    **Content Types Supported:**
    - "course": Course objects from the courses app
    - "post": Blog post objects from the blog app
    - "product": Product objects from the shop app

    **How it works:**
    - First call: Adds item to favorites (is_favorited: true)
    - Second call with same data: Removes item from favorites (is_favorited: false)
    - Third call with same data: Adds item back to favorites (is_favorited: true)
    - And so on...

    **Usage Examples:**

    Add a course to favorites:
    ```json
    {
        "content_type": "course",
        "object_id": 123
    }
    ```

    Add a blog post to favorites:
    ```json
    {
        "content_type": "post",
        "object_id": 456
    }
    ```

    Add a product to favorites:
    ```json
    {
        "content_type": "product",
        "object_id": 789
    }
    ```

    Remove from favorites: Call the same endpoint again with identical data.
    """

    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                "content_type": openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description="Content type of the item to favorite. Must be one of: 'course', 'post', 'product'",
                    enum=["course", "post", "product"],
                    example="course",
                ),
                "object_id": openapi.Schema(
                    type=openapi.TYPE_INTEGER,
                    description="ID of the specific item to toggle favorite status",
                    example=123,
                ),
            },
            required=["content_type", "object_id"],
            example={"content_type": "course", "object_id": 123},
        ),
        responses={
            200: openapi.Response(
                description="Favorite status toggled successfully",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "message": openapi.Schema(
                            type=openapi.TYPE_STRING,
                            description="Success message indicating whether item was added or removed from favorites",
                            example="Item added to favorites.",
                        ),
                        "is_favorited": openapi.Schema(
                            type=openapi.TYPE_BOOLEAN,
                            description="Current favorite status after the operation (true = favorited, false = not favorited)",
                            example=True,
                        ),
                    },
                ),
                examples={
                    "application/json": {
                        "add_example": {
                            "summary": "Item added to favorites",
                            "value": {
                                "message": "Item added to favorites.",
                                "is_favorited": True,
                            },
                        },
                        "remove_example": {
                            "summary": "Item removed from favorites",
                            "value": {
                                "message": "Item removed from favorites.",
                                "is_favorited": False,
                            },
                        },
                    }
                },
            ),
            400: openapi.Response(
                description="Invalid request data",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "error": openapi.Schema(
                            type=openapi.TYPE_STRING,
                            description="Error message",
                            example="content_type and object_id are required.",
                        )
                    },
                ),
            ),
            404: openapi.Response(
                description="Object not found",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "error": openapi.Schema(
                            type=openapi.TYPE_STRING,
                            description="Error message",
                            example="Object not found.",
                        )
                    },
                ),
            ),
        },
        tags=["Favorites"],
        operation_description="""
        Toggle favorite status of any content type (courses, blog posts, products).

        **Content Types:**
        - `course`: Educational courses from the courses app
        - `post`: Blog articles from the blog app
        - `product`: Shop items from the shop app

        **Toggle Behavior:**
        - First call with new item: Adds to favorites
        - Subsequent calls with same item: Toggles between favorited/unfavorited

        **Authentication Required:** Yes

        **Request Examples:**

        **Add course to favorites:**
        ```json
        {
            "content_type": "course",
            "object_id": 123
        }
        ```

        **Add blog post to favorites:**
        ```json
        {
            "content_type": "post",
            "object_id": 456
        }
        ```

        **Add product to favorites:**
        ```json
        {
            "content_type": "product",
            "object_id": 789
        }
        ```

        **Remove from favorites:** Call the same endpoint again with identical data.
        """,
    )
    def post(self, request, *args, **kwargs):
        """Toggle favorite status of any content type"""
        content_type_name = request.data.get("content_type")
        object_id = request.data.get("object_id")

        if not content_type_name or not object_id:
            return Response(
                {"error": _("content_type and object_id are required.")},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            # Get content type
            content_type = ContentType.objects.get(model=content_type_name)
            # Get the actual object
            model_class = content_type.model_class()
            model_class.objects.get(id=object_id)
        except ContentType.DoesNotExist:
            return Response(
                {"error": _("Invalid content type.")},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except model_class.DoesNotExist:
            return Response(
                {"error": _("Object not found.")},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Get or create favorite record
        favorite, created = Favorite.objects.get_or_create(
            user=request.user,
            content_type=content_type,
            object_id=object_id,
            defaults={"is_favorited": True},
        )

        if created:
            message = _("Item added to favorites.")
            is_favorited = True
        else:
            # Toggle existing record
            favorite.is_favorited = not favorite.is_favorited
            favorite.save()
            is_favorited = favorite.is_favorited
            message = (
                _("Item added to favorites.")
                if is_favorited
                else _("Item removed from favorites.")
            )

        return Response(
            {"message": message, "is_favorited": is_favorited},
            status=status.HTTP_200_OK,
        )


class CommentLikeView(generics.GenericAPIView):
    """Like a comment. Repeated calls are idempotent."""

    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        responses={200: openapi.Response(description="Comment liked")},
        tags=["Comments"],
        operation_description="Like a comment (authentication required).",
    )
    def post(self, request, *args, **kwargs):
        comment = get_object_or_404(Comment, pk=kwargs["pk"])
        CommentLike.objects.get_or_create(user=request.user, comment=comment)
        return Response(
            {
                "likes_count": comment.likes.count(),
                "is_liked": True,
            },
            status=status.HTTP_200_OK,
        )


class CommentUnlikeView(generics.GenericAPIView):
    """Remove the current user's like from a comment."""

    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        responses={200: openapi.Response(description="Comment unliked")},
        tags=["Comments"],
        operation_description="Remove your like from a comment (authentication required).",
    )
    def post(self, request, *args, **kwargs):
        comment = get_object_or_404(Comment, pk=kwargs["pk"])
        CommentLike.objects.filter(user=request.user, comment=comment).delete()
        return Response(
            {
                "likes_count": comment.likes.count(),
                "is_liked": False,
            },
            status=status.HTTP_200_OK,
        )

    @swagger_auto_schema(
        responses={200: openapi.Response(description="Comment unliked")},
        tags=["Comments"],
        operation_description="Remove your like from a comment (authentication required).",
    )
    def delete(self, request, *args, **kwargs):
        return self.post(request, *args, **kwargs)


class CommentReplyListCreateView(generics.GenericAPIView):
    """Public list of approved replies; authenticated users can add replies."""

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsAuthenticated()]

    def get_comment(self):
        return get_object_or_404(Comment, pk=self.kwargs["pk"])

    def get_serializer_class(self):
        if self.request.method == "POST":
            return CommentReplyCreateSerializer
        return CommentReplySerializer

    @swagger_auto_schema(
        responses={200: CommentReplySerializer(many=True)},
        tags=["Comments"],
        operation_description="List approved replies for a comment (public).",
    )
    def get(self, request, *args, **kwargs):
        comment = self.get_comment()
        replies = (
            CommentReply.objects.filter(comment=comment, is_approved=True)
            .select_related("user")
            .order_by("created_at")
        )
        serializer = CommentReplySerializer(replies, many=True, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        request_body=CommentReplyCreateSerializer,
        responses={201: CommentReplySerializer},
        tags=["Comments"],
        operation_description="Add a reply to a comment (authentication required).",
    )
    def post(self, request, *args, **kwargs):
        comment = self.get_comment()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reply = serializer.save(user=request.user, comment=comment)
        return Response(
            CommentReplySerializer(reply, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )
