from django.urls import path

from .views import CategoryListView, PostDetailView, PostListView, RelatedPostsView, TagListView

app_name = "blog"

urlpatterns = [
    path("list/", PostListView.as_view(), name="post-list"),
    path("detail/<int:id>/", PostDetailView.as_view(), name="post-detail"),
    path("related/<int:post_id>/", RelatedPostsView.as_view(), name="related-posts"),
    path("categories/", CategoryListView.as_view(), name="category-list"),
    path("tags/", TagListView.as_view(), name="tag-list"),
]
