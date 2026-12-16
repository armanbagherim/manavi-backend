from django.urls import path

from .views import (
    AddCourseToBasketView,
    CategoryListView,
    CourseCategoryDetailView,
    CourseDetailView,
    CourseListView,
    EpisodeDownloadView,
    EnrollFreeCourseView,
    LearningPathDetailView,
    LearningPathListView,
    MarkEpisodeWatchedView,
    RelatedCoursesView,
)

app_name = "courses"

urlpatterns = [
    path("list/", CourseListView.as_view(), name="course-list"),
    path("detail/<int:id>/", CourseDetailView.as_view(), name="course-detail"),
    path(
        "related/<int:course_id>/", RelatedCoursesView.as_view(), name="related-courses"
    ),
    path("categories/", CategoryListView.as_view(), name="category-list"),
    path(
        "categories/<str:slug>/",
        CourseCategoryDetailView.as_view(),
        name="category-detail",
    ),
    path("basket/add/", AddCourseToBasketView.as_view(), name="add-course-to-basket"),
    path(
        "<int:course_id>/enroll/",
        EnrollFreeCourseView.as_view(),
        name="enroll-free-course",
    ),
    path(
        "episode/<int:episode_id>/watch/",
        MarkEpisodeWatchedView.as_view(),
        name="mark-episode-watched",
    ),
    path("paths/", LearningPathListView.as_view(), name="learning-path-list"),
    path(
        "paths/<str:slug>/",
        LearningPathDetailView.as_view(),
        name="learning-path-detail",
    ),
    path(
        "episodes/<int:id>/download/",
        EpisodeDownloadView.as_view(),
        name="episode-download",
    ),
]
