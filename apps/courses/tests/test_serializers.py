from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APITestCase

from apps.courses.models import FAQ, Category, Chapter, Course, Episode, FavoriteCourse
from apps.courses.serializers import (
    CategorySerializer,
    ChapterSerializer,
    CourseDetailSerializer,
    CourseListSerializer,
    EpisodeSerializer,
    FAQSerializer,
)

User = get_user_model()


class CategorySerializerTest(TestCase):
    def setUp(self):
        self.category = Category.objects.create(title="Programming", slug="programming", is_active=True)

    def test_category_serializer_valid_data(self):
        """Test CategorySerializer with valid data."""
        serializer = CategorySerializer(self.category)
        data = serializer.data

        self.assertEqual(data["id"], self.category.id)
        self.assertEqual(data["title"], "Programming")
        self.assertEqual(data["slug"], "programming")
        self.assertTrue(data["is_active"])
        self.assertIn("courses_count", data)

    def test_category_serializer_fields(self):
        """Test CategorySerializer field structure."""
        serializer = CategorySerializer(self.category)
        data = serializer.data

        self.assertIn("id", data)
        self.assertIn("title", data)
        self.assertIn("slug", data)
        self.assertIn("is_active", data)
        self.assertIn("courses_count", data)
        self.assertIsInstance(data["id"], int)
        self.assertIsInstance(data["title"], str)
        self.assertIsInstance(data["slug"], str)
        self.assertIsInstance(data["is_active"], bool)
        self.assertIsInstance(data["courses_count"], int)

    def test_category_serializer_readonly_fields(self):
        """Test CategorySerializer readonly fields."""
        serializer = CategorySerializer(self.category)
        data = serializer.data

        # These fields should be read-only
        self.assertIn("id", data)
        self.assertIn("courses_count", data)

    def test_category_serializer_courses_count(self):
        """Test CategorySerializer courses_count method."""
        # Create a user and course to test courses_count
        user = User.objects.create(username="testuser", email="test@example.com")
        course = Course.objects.create(
            title="Python Basics",
            sub_title="Learn Python from scratch",
            description="A comprehensive Python course for beginners",
            author=user,
            category=self.category,
            type=Course.CourseType.ONLINE,
            status=Course.CourseStatus.UPCOMING,
            level=Course.CourseLevel.BEGINNER,
            price=100,
            slug="python-basics",
            is_active=True,
        )

        serializer = CategorySerializer(self.category)
        data = serializer.data

        # Should return count of active courses in this category
        self.assertEqual(data["courses_count"], 1)


class CourseListSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Programming", slug="programming", is_active=True)
        self.course = Course.objects.create(
            title="Python Basics",
            sub_title="Learn Python from scratch",
            description="A comprehensive Python course for beginners",
            author=self.user,
            category=self.category,
            type=Course.CourseType.ONLINE,
            status=Course.CourseStatus.UPCOMING,
            level=Course.CourseLevel.BEGINNER,
            price=100,
            slug="python-basics",
            is_active=True,
        )

    def test_course_list_serializer_valid_data(self):
        """Test CourseListSerializer with valid data."""
        serializer = CourseListSerializer(self.course)
        data = serializer.data

        self.assertEqual(data["id"], self.course.id)
        self.assertEqual(data["title"], "Python Basics")
        self.assertEqual(data["sub_title"], "Learn Python from scratch")
        self.assertEqual(data["price"], 100)
        self.assertEqual(data["slug"], "python-basics")
        self.assertIn("is_favorite", data)

    def test_course_list_serializer_fields(self):
        """Test CourseListSerializer field structure."""
        serializer = CourseListSerializer(self.course)
        data = serializer.data

        self.assertIn("id", data)
        self.assertIn("title", data)
        self.assertIn("sub_title", data)
        self.assertIn("price", data)
        self.assertIn("slug", data)
        self.assertIn("is_favorite", data)
        self.assertIsInstance(data["id"], int)
        self.assertIsInstance(data["title"], str)
        self.assertIsInstance(data["sub_title"], str)
        self.assertIsInstance(data["price"], int)
        self.assertIsInstance(data["slug"], str)

    def test_course_list_serializer_author_data(self):
        """Test CourseListSerializer author data."""
        serializer = CourseListSerializer(self.course)
        data = serializer.data

        # CourseListSerializer doesn't include author field
        self.assertNotIn("author", data)

    def test_course_list_serializer_is_favorite_unauthenticated(self):
        """Test CourseListSerializer is_favorite for unauthenticated user."""
        serializer = CourseListSerializer(self.course)
        data = serializer.data

        # Should be False for unauthenticated users
        self.assertFalse(data["is_favorite"])


class CourseDetailSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Programming", slug="programming", is_active=True)
        self.course = Course.objects.create(
            title="Python Basics",
            sub_title="Learn Python from scratch",
            description="A comprehensive Python course for beginners",
            author=self.user,
            category=self.category,
            type=Course.CourseType.ONLINE,
            status=Course.CourseStatus.UPCOMING,
            level=Course.CourseLevel.BEGINNER,
            price=100,
            slug="python-basics",
            is_active=True,
        )

    def test_course_detail_serializer_valid_data(self):
        """Test CourseDetailSerializer with valid data."""
        serializer = CourseDetailSerializer(self.course)
        data = serializer.data

        self.assertEqual(data["id"], self.course.id)
        self.assertEqual(data["title"], "Python Basics")
        self.assertEqual(data["sub_title"], "Learn Python from scratch")
        self.assertEqual(data["description"], "A comprehensive Python course for beginners")
        self.assertEqual(data["price"], 100)
        self.assertEqual(data["slug"], "python-basics")
        self.assertIn("author", data)
        self.assertIn("category", data)
        self.assertIn("chapters", data)
        self.assertIn("faqs", data)
        self.assertIn("is_favorite", data)

    def test_course_detail_serializer_fields(self):
        """Test CourseDetailSerializer field structure."""
        serializer = CourseDetailSerializer(self.course)
        data = serializer.data

        self.assertIn("id", data)
        self.assertIn("title", data)
        self.assertIn("sub_title", data)
        self.assertIn("description", data)
        self.assertIn("price", data)
        self.assertIn("slug", data)
        self.assertIn("author", data)
        self.assertIn("category", data)
        self.assertIn("chapters", data)
        self.assertIn("faqs", data)
        self.assertIn("is_favorite", data)
        self.assertIsInstance(data["id"], int)
        self.assertIsInstance(data["title"], str)
        self.assertIsInstance(data["sub_title"], str)
        self.assertIsInstance(data["description"], str)
        self.assertIsInstance(data["price"], int)
        self.assertIsInstance(data["slug"], str)
        self.assertIsInstance(data["chapters"], list)
        self.assertIsInstance(data["faqs"], list)

    def test_course_detail_serializer_category_data(self):
        """Test CourseDetailSerializer category data."""
        serializer = CourseDetailSerializer(self.course)
        data = serializer.data

        self.assertIn("category", data)
        # Category is a StringRelatedField, so it returns the string representation
        self.assertEqual(data["category"], "Programming")

    def test_course_detail_serializer_chapters_data(self):
        """Test CourseDetailSerializer chapters data."""
        # Create a chapter for the course
        chapter = Chapter.objects.create(title="Introduction to Python", course=self.course)

        serializer = CourseDetailSerializer(self.course)
        data = serializer.data

        self.assertIn("chapters", data)
        chapters_data = data["chapters"]
        self.assertEqual(len(chapters_data), 1)
        self.assertEqual(chapters_data[0]["id"], chapter.id)
        self.assertEqual(chapters_data[0]["title"], "Introduction to Python")

    def test_course_detail_serializer_faqs_data(self):
        """Test CourseDetailSerializer faqs data."""
        # Create an FAQ for the course
        faq = FAQ.objects.create(
            question="What is Python?",
            answer="Python is a programming language.",
            course=self.course,
            priority=1,
            is_active=True,
        )

        # For unauthenticated users, FAQs should be empty
        serializer = CourseDetailSerializer(self.course)
        data = serializer.data

        self.assertIn("faqs", data)
        faqs_data = data["faqs"]
        # FAQs are only shown to users with course access, so empty for unauthenticated users
        self.assertEqual(len(faqs_data), 0)

    def test_course_detail_serializer_is_favorite_unauthenticated(self):
        """Test CourseDetailSerializer is_favorite for unauthenticated user."""
        serializer = CourseDetailSerializer(self.course)
        data = serializer.data

        # Should be False for unauthenticated users
        self.assertFalse(data["is_favorite"])


class ChapterSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Programming", slug="programming", is_active=True)
        self.course = Course.objects.create(
            title="Python Basics",
            sub_title="Learn Python from scratch",
            description="A comprehensive Python course for beginners",
            author=self.user,
            category=self.category,
            type=Course.CourseType.ONLINE,
            status=Course.CourseStatus.UPCOMING,
            level=Course.CourseLevel.BEGINNER,
            price=100,
            slug="python-basics",
            is_active=True,
        )
        self.chapter = Chapter.objects.create(title="Introduction to Python", course=self.course)

    def test_chapter_serializer_valid_data(self):
        """Test ChapterSerializer with valid data."""
        serializer = ChapterSerializer(self.chapter)
        data = serializer.data

        self.assertEqual(data["id"], self.chapter.id)
        self.assertEqual(data["title"], "Introduction to Python")
        self.assertIn("episodes", data)
        self.assertIn("is_watched", data)
        self.assertIn("total_time", data)

    def test_chapter_serializer_fields(self):
        """Test ChapterSerializer field structure."""
        serializer = ChapterSerializer(self.chapter)
        data = serializer.data

        self.assertIn("id", data)
        self.assertIn("title", data)
        self.assertIn("priority", data)
        self.assertIn("episodes", data)
        self.assertIn("is_watched", data)
        self.assertIn("total_time", data)
        self.assertIsInstance(data["id"], int)
        self.assertIsInstance(data["title"], str)
        self.assertIsInstance(data["priority"], int)
        self.assertIsInstance(data["episodes"], list)

    def test_chapter_serializer_episodes_data(self):
        """Test ChapterSerializer episodes data."""
        # Create an episode for the chapter
        episode = Episode.objects.create(title="What is Python?", chapter=self.chapter, estimated_time=30, is_active=True)

        serializer = ChapterSerializer(self.chapter)
        data = serializer.data

        self.assertIn("episodes", data)
        episodes_data = data["episodes"]
        self.assertEqual(len(episodes_data), 1)
        self.assertEqual(episodes_data[0]["id"], episode.id)
        self.assertEqual(episodes_data[0]["title"], "What is Python?")


class EpisodeSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Programming", slug="programming", is_active=True)
        self.course = Course.objects.create(
            title="Python Basics",
            sub_title="Learn Python from scratch",
            description="A comprehensive Python course for beginners",
            author=self.user,
            category=self.category,
            type=Course.CourseType.ONLINE,
            status=Course.CourseStatus.UPCOMING,
            level=Course.CourseLevel.BEGINNER,
            price=100,
            slug="python-basics",
            is_active=True,
        )
        self.chapter = Chapter.objects.create(title="Introduction to Python", course=self.course)
        self.episode = Episode.objects.create(title="What is Python?", chapter=self.chapter, estimated_time=30, is_active=True)

    def test_episode_serializer_valid_data(self):
        """Test EpisodeSerializer with valid data."""
        serializer = EpisodeSerializer(self.episode)
        data = serializer.data

        self.assertEqual(data["id"], self.episode.id)
        self.assertEqual(data["title"], "What is Python?")
        self.assertEqual(data["estimated_time"], 30)
        self.assertIn("is_watched", data)
        self.assertIn("file", data)
        self.assertIn("file_format", data)

    def test_episode_serializer_fields(self):
        """Test EpisodeSerializer field structure."""
        serializer = EpisodeSerializer(self.episode)
        data = serializer.data

        self.assertIn("id", data)
        self.assertIn("title", data)
        self.assertIn("estimated_time", data)
        self.assertIn("is_watched", data)
        self.assertIn("file", data)
        self.assertIn("file_format", data)
        self.assertIsInstance(data["id"], int)
        self.assertIsInstance(data["title"], str)
        self.assertIsInstance(data["estimated_time"], int)

    def test_episode_serializer_is_watched_unauthenticated(self):
        """Test EpisodeSerializer is_watched for unauthenticated user."""
        serializer = EpisodeSerializer(self.episode)
        data = serializer.data

        # Should be None for unauthenticated users
        self.assertIsNone(data["is_watched"])


class FAQSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Programming", slug="programming", is_active=True)
        self.course = Course.objects.create(
            title="Python Basics",
            sub_title="Learn Python from scratch",
            description="A comprehensive Python course for beginners",
            author=self.user,
            category=self.category,
            type=Course.CourseType.ONLINE,
            status=Course.CourseStatus.UPCOMING,
            level=Course.CourseLevel.BEGINNER,
            price=100,
            slug="python-basics",
            is_active=True,
        )
        self.faq = FAQ.objects.create(
            question="What is Python?", answer="Python is a programming language.", course=self.course, priority=1
        )

    def test_faq_serializer_valid_data(self):
        """Test FAQSerializer with valid data."""
        serializer = FAQSerializer(self.faq)
        data = serializer.data

        self.assertEqual(data["id"], self.faq.id)
        self.assertEqual(data["question"], "What is Python?")
        self.assertEqual(data["answer"], "Python is a programming language.")
        self.assertEqual(data["priority"], 1)

    def test_faq_serializer_fields(self):
        """Test FAQSerializer field structure."""
        serializer = FAQSerializer(self.faq)
        data = serializer.data

        self.assertIn("id", data)
        self.assertIn("question", data)
        self.assertIn("answer", data)
        self.assertIn("priority", data)
        self.assertIsInstance(data["id"], int)
        self.assertIsInstance(data["question"], str)
        self.assertIsInstance(data["answer"], str)
        self.assertIsInstance(data["priority"], int)

    def test_faq_serializer_readonly_fields(self):
        """Test FAQSerializer readonly fields."""
        serializer = FAQSerializer(self.faq)
        data = serializer.data

        # These fields should be read-only
        self.assertIn("id", data)
        self.assertIn("priority", data)
