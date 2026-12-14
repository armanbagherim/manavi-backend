from html.parser import HTMLParser

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import translation

from apps.courses.models import Chapter, Course, Episode


class InlineGroups(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.groups = {}
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "div" and "inline-group" in attrs.get("class", "").split():
            self.groups[attrs.get("id")] = attrs


class CourseAdminInlineTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_superuser(
            username="chapter-inline-admin", email="inline@example.test", password="test-only-password",
        )
        cls.course = Course.objects.create(
            title="Inline course", author=cls.user, slug="inline-course",
            type="online", status="ongoing", price=0,
        )
        cls.chapter = Chapter.objects.create(course=cls.course, title="Existing chapter")
        cls.episode = Episode.objects.create(
            chapter=cls.chapter, title="Existing episode", slug="inline-episode",
        )

    def setUp(self):
        self.client.force_login(self.user)

    def test_change_form_uses_the_same_tab_key_as_unfold(self):
        url = reverse("admin:courses_course_change", args=[self.course.pk])
        for language, tab in (("fa", "فصل"), ("en", "chapter")):
            with self.subTest(language=language), translation.override(language):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                html = response.content.decode()
                groups = InlineGroups(html).groups
                self.assertEqual(groups["chapters-group"].get("x-show"), f"activeTab == '{tab}'")
                self.assertIn(f"activeTab = '{tab}'", html)
                self.assertNotIn("x-show", groups["chapters-0-episodes-group"])
                self.assertContains(response, 'value="Existing chapter"')
                self.assertContains(response, 'value="Existing episode"')
                self.assertContains(response, "زمان تخمینی (دقیقه)")
                self.assertContains(response, "مدت واقعی (ثانیه)")
                self.assertNotIn("handleNestedInlineTabs", html)

    def test_add_form_exposes_the_chapter_tab(self):
        with translation.override("fa"):
            response = self.client.get(reverse("admin:courses_course_add"))
        self.assertEqual(response.status_code, 200)
        groups = InlineGroups(response.content.decode()).groups
        self.assertEqual(groups["chapters-group"].get("x-show"), "activeTab == 'فصل'")
        self.assertContains(response, 'name="chapters-TOTAL_FORMS"')
        self.assertContains(response, 'name="chapters-0-episodes-TOTAL_FORMS"')

    def test_standalone_chapter_keeps_episodes_on_general_tab(self):
        response = self.client.get(reverse("admin:courses_chapter_change", args=[self.chapter.pk]))
        self.assertEqual(response.status_code, 200)
        groups = InlineGroups(response.content.decode()).groups
        self.assertEqual(groups["episodes-group"].get("x-show"), "activeTab == 'general'")
