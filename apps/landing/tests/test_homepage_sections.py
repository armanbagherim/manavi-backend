from importlib import import_module
from types import SimpleNamespace

from django.apps import apps as django_apps
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from rest_framework.test import APIClient

from apps.courses.models import Course
from apps.landing.models import AppRelease, Slider, SliderItem


class HomepageSectionsApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create(username="homepage-editorial-test")
        # Some historic migrations seed courses with these primary keys. The
        # isolated test database owns them; clear only the IDs used by these tests.
        Course.objects.filter(id__in=(1, 2, 3, 12, 16)).delete()

    def create_course(self, *, course_id, slug, active=True):
        course = Course(
            id=course_id,
            title=f"Course {course_id}",
            sub_title="",
            description="",
            author=self.user,
            price=0,
            slug=slug,
            is_active=active,
        )
        # BaseModel intentionally regenerates slugs on save; bulk_create here
        # keeps the production slug fixture exact for the API's ID+slug guard.
        Course.objects.bulk_create([course])
        return course

    def test_sections_return_curated_live_courses_in_editorial_order(self):
        workshop = self.create_course(course_id=3, slug="کارگاههای-شکرگزاری")
        self.create_course(course_id=1, slug="گفت-و-گوهای-صبحگاهی-577")
        self.create_course(course_id=2, slug="گفت-و-گوهای-عصرگاهی")
        self.create_course(course_id=12, slug="دوره-مدرسه-معنوی-912411")
        self.create_course(course_id=16, slug="مباحث-متنوع")
        self.assertEqual(workshop.slug, "کارگاههای-شکرگزاری")
        self.assertTrue(Course.objects.filter(id=3, slug="کارگاههای-شکرگزاری", is_active=True).exists())

        response = self.client.get("/api/v1/pages/homepage-sections/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["version"], 1)
        sections = {section["key"]: section for section in response.data["sections"]}
        self.assertEqual(
            [course["id"] for course in sections["daily_conversations"]["courses"]],
            [3, 1, 2, 12],
        )
        self.assertEqual(
            [course["id"] for course in sections["foundational_offline"]["courses"]],
            [16],
        )
        self.assertTrue(sections["daily_conversations"]["courses"][0]["is_free"])
        self.assertEqual(sections["practical_courses"]["courses"], [])

    def test_wrong_slug_and_inactive_course_are_not_misclassified(self):
        self.create_course(course_id=3, slug="unrelated-course")
        self.create_course(course_id=1, slug="گفت-و-گوهای-صبحگاهی-577", active=False)

        response = self.client.get("/api/v1/pages/homepage-sections/")

        self.assertEqual(response.status_code, 200)
        daily = next(section for section in response.data["sections"] if section["key"] == "daily_conversations")
        self.assertEqual(daily["courses"], [])

    def test_candidate_release_migration_keeps_v4_private(self):
        candidate = AppRelease.objects.get(version_code=4)
        self.assertEqual(candidate.version_name, "1.0.0")
        self.assertFalse(candidate.published)
        self.assertFalse(candidate.mandatory)
        self.assertEqual(candidate.bazaar_url, "")
        self.assertEqual(candidate.myket_url, "")
        self.assertEqual(candidate.direct_url, "")

    def test_hero_copy_migration_is_guarded_and_idempotent(self):
        migration = import_module("apps.landing.migrations.0029_employer_homepage_copy")
        slider = Slider.objects.create(name="migration-test", is_active=True)
        slide = SliderItem.objects.create(
            slider=slider,
            title=migration.HERO_TITLE,
            description="old description",
            image="",
            primary_button_text="مشاهده دوره",
            primary_button_url=migration.OLD_URL,
            sort_order=1,
            is_active=True,
        )
        schema_editor = SimpleNamespace(connection=connection)

        migration.update_first_employer_slide(django_apps, schema_editor)
        slide.refresh_from_db()
        self.assertEqual(slide.primary_button_text, "همه دوره‌ها")
        self.assertEqual(slide.primary_button_url, "/courses")
        self.assertEqual(slide.description, migration.NEW_DESCRIPTION)

        migration.update_first_employer_slide(django_apps, schema_editor)
        slide.refresh_from_db()
        self.assertEqual(slide.primary_button_text, "همه دوره‌ها")
