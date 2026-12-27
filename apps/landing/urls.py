from django.urls import path
from rest_framework.routers import SimpleRouter

from .homepage_sections import HomepageSectionsAPIView
from .views import (
    AboutUsGenericViewSet,
    HomeSliderViewSet,
    LandingGenericViewSet,
    RadioPostViewSet,
    RadioViewSet,
    SliderItemViewSet,
    SliderViewSet,
    UserReviewsGenericViewSet,
)

router = SimpleRouter()
router.register("landing", LandingGenericViewSet, basename="landing")
router.register("about-us", AboutUsGenericViewSet, basename="about-us")
router.register("user-reviews", UserReviewsGenericViewSet, basename="user-reviews")
router.register("radio", RadioViewSet, basename="radio")
router.register("radio-posts", RadioPostViewSet, basename="radio-post")
router.register("home-slider", HomeSliderViewSet, basename="home-slider")
router.register("slider", SliderViewSet, basename="slider")
router.register("slider-items", SliderItemViewSet, basename="slider-item")

urlpatterns = [
    path("homepage-sections/", HomepageSectionsAPIView.as_view(), name="homepage-sections"),
] + router.urls
