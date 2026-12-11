from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from apps.base.models import UserReview
from apps.landing.models import AboutUs, Landing, LandingStatistics


class LandingViewSetTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.list_url = reverse("landing-list")

        # Create user for ForeignKey fields
        User = get_user_model()
        self.user = User.objects.create(username="editor", email="editor@example.com")

        # Prepare dummy files
        self.banner_file = SimpleUploadedFile(
            name="banner.jpg",
            content=b"fake-image-bytes",
            content_type="image/jpeg",
        )

        self.video_file = SimpleUploadedFile(
            name="achv.mp4",
            content=b"fake-video-bytes",
            content_type="video/mp4",
        )

        # Create user reviews
        self.review1 = UserReview.objects.create(title="A1", description="D1", video=self.video_file)
        self.review2 = UserReview.objects.create(title="A2", description="D2", video=self.video_file)

        # Create landing and relate user reviews
        self.landing = Landing.objects.create(
            banner=self.banner_file,
            updated_by=self.user,
        )
        self.landing.reviews.set([self.review1, self.review2])

        # Create statistics for landing
        LandingStatistics.objects.create(landing=self.landing, title="Total Podcasts", value="10")
        LandingStatistics.objects.create(landing=self.landing, title="Total Free Courses", value="5")
        LandingStatistics.objects.create(landing=self.landing, title="Total Students", value="1000")
        LandingStatistics.objects.create(landing=self.landing, title="Total Videos", value="200")

        self.detail_url = reverse("landing-detail", args=[self.landing.id])

    def test_list_returns_first_landing(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], self.landing.id)
        # Check statistics are present
        self.assertIn("statistics", response.data)
        self.assertEqual(len(response.data["statistics"]), 4)
        # nested user reviews present
        self.assertIn("reviews", response.data)
        self.assertEqual(len(response.data["reviews"]), 2)
        self.assertEqual(response.data["reviews"][0]["id"], self.review1.id)
        self.assertEqual(response.data["reviews"][1]["id"], self.review2.id)

    def test_retrieve_ignores_pk_and_returns_first_landing(self):
        # Even though the view ignores pk, ensure the endpoint responds correctly
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], self.landing.id)


class AboutUsViewSetTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.list_url = reverse("about-us-list")

        # Create user for ForeignKey fields
        User = get_user_model()
        self.user = User.objects.create(username="editor", email="editor@example.com")

        # Prepare dummy files
        self.hero_image_file = SimpleUploadedFile(
            name="hero.jpg",
            content=b"fake-image-bytes",
            content_type="image/jpeg",
        )

        self.hero_mobile_file = SimpleUploadedFile(
            name="hero_mobile.jpg",
            content=b"fake-image-bytes",
            content_type="image/jpeg",
        )

        self.video_file = SimpleUploadedFile(
            name="about.mp4",
            content=b"fake-video-bytes",
            content_type="video/mp4",
        )

        # Create about us instance
        self.about_us = AboutUs.objects.create(
            hero_image=self.hero_image_file,
            hero_image_mobile=self.hero_mobile_file,
            journey_start_summary="<p>Our journey started in 2020...</p>",
            about="<p>We are a leading educational platform...</p>",
            about_video=self.video_file,
            our_mission="<p>Our mission is to provide quality education...</p>",
            updated_by=self.user,
        )

        self.detail_url = reverse("about-us-detail", args=[self.about_us.id])

    def test_list_returns_first_about_us(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], self.about_us.id)
        self.assertIn("hero_image", response.data)
        self.assertIn("hero_image_mobile", response.data)
        self.assertIn("journey_start_summary", response.data)
        self.assertIn("about", response.data)
        self.assertIn("about_video", response.data)
        self.assertIn("our_mission", response.data)
        self.assertIn("created_at", response.data)

    def test_retrieve_ignores_pk_and_returns_first_about_us(self):
        # Even though the view ignores pk, ensure the endpoint responds correctly
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], self.about_us.id)

    def test_list_returns_404_when_no_about_us_exists(self):
        # Delete the about us instance
        AboutUs.objects.all().delete()

        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn("detail", response.data)
        self.assertEqual(response.data["detail"], "No About Us content found")

    def test_retrieve_returns_404_when_no_about_us_exists(self):
        # Delete the about us instance
        AboutUs.objects.all().delete()

        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn("detail", response.data)
        self.assertEqual(response.data["detail"], "No About Us content found")
