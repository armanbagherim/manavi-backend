from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, TestCase
from django.urls import reverse

from apps.landing.models import AboutUs, Landing


class LandingAdminChangelistTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()

        User = get_user_model()

        try:
            self.admin_user = User.objects.get(username="admin")
        except User.DoesNotExist:
            self.admin_user = User.objects.create_superuser(
                username="admin",
                email="admin@example.com",
                password=User.objects.make_random_password(),
            )

        self.client.force_login(self.admin_user)

    def test_changelist_redirects_to_add_when_no_landing(self):
        # Ensure no landing exists
        Landing.objects.all().delete()

        changelist_url = reverse("admin:landing_landing_changelist")
        add_url = reverse("admin:landing_landing_add")

        response = self.client.get(changelist_url, follow=False)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], add_url)

    def test_changelist_redirects_to_change_when_landing_exists(self):
        # Create minimal landing instance
        User = get_user_model()
        editor = User.objects.create(username="editor", email="e@example.com")
        banner_file = SimpleUploadedFile(name="banner.jpg", content=b"fake-image-bytes", content_type="image/jpeg")
        landing = Landing.objects.create(
            banner=banner_file,
            updated_by=editor,
        )

        changelist_url = reverse("admin:landing_landing_changelist")
        change_url = reverse("admin:landing_landing_change", args=[landing.id])

        response = self.client.get(changelist_url, follow=False)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], change_url)

    def test_has_add_permission_allows_add_only_when_no_landing(self):
        # Access admin instance
        model_admin = admin.site._registry[Landing]

        # No Landing: should allow add
        request = self.factory.get("/")
        request.user = self.admin_user
        self.assertTrue(model_admin.has_add_permission(request))

        # Create a Landing: should disallow add
        User = get_user_model()
        editor = User.objects.create(username="ed2")
        banner_file = SimpleUploadedFile(name="banner.jpg", content=b"fake-image-bytes", content_type="image/jpeg")
        Landing.objects.create(
            banner=banner_file,
            updated_by=editor,
        )

        self.assertFalse(model_admin.has_add_permission(request))


class AboutUsAdminChangelistTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()

        User = get_user_model()

        try:
            self.admin_user = User.objects.get(username="admin")
        except User.DoesNotExist:
            self.admin_user = User.objects.create_superuser(
                username="admin",
                email="admin@example.com",
                password=User.objects.make_random_password(),
            )

        self.client.force_login(self.admin_user)

    def test_changelist_redirects_to_add_when_no_about_us(self):
        # Ensure no about us exists
        AboutUs.objects.all().delete()

        changelist_url = reverse("admin:landing_aboutus_changelist")
        add_url = reverse("admin:landing_aboutus_add")

        response = self.client.get(changelist_url, follow=False)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], add_url)

    def test_changelist_redirects_to_change_when_about_us_exists(self):
        # Create minimal about us instance
        User = get_user_model()
        editor = User.objects.create(username="editor", email="e@example.com")
        hero_image_file = SimpleUploadedFile(name="hero.jpg", content=b"fake-image-bytes", content_type="image/jpeg")
        about_us = AboutUs.objects.create(
            hero_image=hero_image_file,
            updated_by=editor,
        )

        changelist_url = reverse("admin:landing_aboutus_changelist")
        change_url = reverse("admin:landing_aboutus_change", args=[about_us.id])

        response = self.client.get(changelist_url, follow=False)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], change_url)

    def test_has_add_permission_allows_add_only_when_no_about_us(self):
        # Access admin instance
        model_admin = admin.site._registry[AboutUs]

        # No AboutUs: should allow add
        request = self.factory.get("/")
        request.user = self.admin_user
        self.assertTrue(model_admin.has_add_permission(request))

        # Create an AboutUs: should disallow add
        User = get_user_model()
        editor = User.objects.create(username="ed2")
        hero_image_file = SimpleUploadedFile(name="hero.jpg", content=b"fake-image-bytes", content_type="image/jpeg")
        AboutUs.objects.create(
            hero_image=hero_image_file,
            updated_by=editor,
        )

        self.assertFalse(model_admin.has_add_permission(request))
