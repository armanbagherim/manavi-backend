from django.urls import path

from .views import (
    CityViewSet,
    CommentLikeView,
    CommentReplyListCreateView,
    CommentUnlikeView,
    CommentsViewSet,
    ContactUsCreateAPIView,
    FAQListView,
    ProvinceViewSet,
    ShippingListView,
    ToggleFavoriteView,
)

app_name = "base"

urlpatterns = [
    path("cities/", CityViewSet.as_view(), name="city-list"),
    path("provinces/", ProvinceViewSet.as_view(), name="province-list"),
    path("shipping/", ShippingListView.as_view(), name="shipping-list"),
    path("faq/", FAQListView.as_view(), name="faq-list"),
    path("contact-us/", ContactUsCreateAPIView.as_view(), name="contact-us"),
    path("favorite/", ToggleFavoriteView.as_view(), name="toggle-favorite"),
    path(
        "comments/",
        CommentsViewSet.as_view({"get": "list", "post": "create"}),
        name="comments",
    ),
    path(
        "comments/<int:pk>/like/",
        CommentLikeView.as_view(),
        name="comment-like",
    ),
    path(
        "comments/<int:pk>/unlike/",
        CommentUnlikeView.as_view(),
        name="comment-unlike",
    ),
    path(
        "comments/<int:pk>/replies/",
        CommentReplyListCreateView.as_view(),
        name="comment-replies",
    ),
]
