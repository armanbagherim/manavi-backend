from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.courses.models import FAQ, Category, Chapter, Course, Discount, Episode, FavoriteCourse

User = get_user_model()


class CategoryModelTest(TestCase):
    def setUp(self):
        self.category = Category.objects.create(title="Programming", slug="programming", is_active=True)

    def test_category_creation(self):
        """Test category creation."""
        self.assertEqual(self.category.title, "Programming")
        self.assertEqual(self.category.slug, "programming")
        self.assertTrue(self.category.is_active)
        self.assertIsNotNone(self.category.created_at)

    def test_category_str_representation(self):
        """Test category string representation."""
        self.assertEqual(str(self.category), "Programming")

    def test_category_ordering(self):
        """Test category ordering by title."""
        Category.objects.create(title="Design", slug="design", is_active=True)
        Category.objects.create(title="Business", slug="business", is_active=True)

        categories = Category.objects.all()
        self.assertEqual(categories[0].title, "Business")
        self.assertEqual(categories[1].title, "Design")
        self.assertEqual(categories[2].title, "Programming")

    def test_category_parent_relationship(self):
        """Test category parent-child relationship."""
        parent_category = Category.objects.create(title="Technology", slug="technology", is_active=True)
        child_category = Category.objects.create(
            title="Web Development", slug="web-development", parent=parent_category, is_active=True
        )

        self.assertEqual(child_category.parent, parent_category)
        self.assertIn(child_category, parent_category.children.all())


class CourseModelTest(TestCase):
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

    def test_course_creation(self):
        """Test course creation."""
        self.assertEqual(self.course.title, "Python Basics")
        self.assertEqual(self.course.sub_title, "Learn Python from scratch")
        self.assertEqual(self.course.description, "A comprehensive Python course for beginners")
        self.assertEqual(self.course.author, self.user)
        self.assertEqual(self.course.category, self.category)
        self.assertEqual(self.course.type, Course.CourseType.ONLINE)
        self.assertEqual(self.course.status, Course.CourseStatus.UPCOMING)
        self.assertEqual(self.course.level, Course.CourseLevel.BEGINNER)
        self.assertEqual(self.course.price, 100)
        self.assertEqual(self.course.slug, "python-basics")
        self.assertTrue(self.course.is_active)
        self.assertIsNotNone(self.course.created_at)

    def test_course_str_representation(self):
        """Test course string representation."""
        self.assertEqual(str(self.course), "Python Basics")

    def test_course_is_free_property(self):
        """Test course is_free property."""
        # Course with price > 0
        self.assertFalse(self.course.is_free)

        # Free course
        free_course = Course.objects.create(
            title="Free Course",
            sub_title="Free course",
            description="A free course",
            author=self.user,
            category=self.category,
            price=0,
            slug="free-course",
            is_active=True,
        )
        self.assertTrue(free_course.is_free)

    def test_course_has_discount_property(self):
        """Test course has_discount property."""
        # Course without discount
        self.assertFalse(self.course.has_discount)

        # Course with discount
        Discount.objects.create(
            course=self.course, discount_type=Discount.DiscountType.PERCENT, discount_amount=20, is_active=True
        )
        self.assertTrue(self.course.has_discount)

    def test_course_final_price_property(self):
        """Test course final_price property."""
        # Course without discount
        self.assertEqual(self.course.final_price, 100)

        # Course with percent discount
        Discount.objects.create(
            course=self.course, discount_type=Discount.DiscountType.PERCENT, discount_amount=20, is_active=True
        )
        self.assertEqual(self.course.final_price, 80)  # 100 - 20%

    def test_course_total_time_property(self):
        """Test course total_time property."""
        # Course without chapters
        self.assertEqual(self.course.total_time, 0)

        # Course with chapters and episodes
        chapter = Chapter.objects.create(title="Introduction to Python", course=self.course)
        Episode.objects.create(title="Episode 1", chapter=chapter, estimated_time=30, is_active=True)
        Episode.objects.create(title="Episode 2", chapter=chapter, estimated_time=45, is_active=True)
        self.assertEqual(self.course.total_time, 75)  # 30 + 45

    def test_course_counts_properties(self):
        """Test course count properties."""
        # Course without chapters
        self.assertEqual(self.course.total_chapters_count, 0)
        self.assertEqual(self.course.total_episodes_count, 0)

        # Course with chapters and episodes
        chapter1 = Chapter.objects.create(title="Chapter 1", course=self.course)
        chapter2 = Chapter.objects.create(title="Chapter 2", course=self.course)
        Episode.objects.create(title="Episode 1", chapter=chapter1, estimated_time=30, is_active=True)
        Episode.objects.create(title="Episode 2", chapter=chapter1, estimated_time=45, is_active=True)
        Episode.objects.create(title="Episode 3", chapter=chapter2, estimated_time=60, is_active=True)

        self.assertEqual(self.course.total_chapters_count, 2)
        self.assertEqual(self.course.total_episodes_count, 3)


class ChapterModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Programming", slug="programming", is_active=True)
        self.course = Course.objects.create(
            title="Python Basics",
            sub_title="Learn Python from scratch",
            description="A comprehensive Python course for beginners",
            author=self.user,
            category=self.category,
            price=100,
            slug="python-basics",
            is_active=True,
        )
        self.chapter = Chapter.objects.create(title="Introduction to Python", course=self.course)

    def test_chapter_creation(self):
        """Test chapter creation."""
        self.assertEqual(self.chapter.title, "Introduction to Python")
        self.assertEqual(self.chapter.course, self.course)
        self.assertIsNotNone(self.chapter.created_at)

    def test_chapter_str_representation(self):
        """Test chapter string representation."""
        self.assertEqual(str(self.chapter), "Python Basics - Introduction to Python")

    def test_chapter_ordering(self):
        """Test chapter ordering by priority."""
        chapter2 = Chapter.objects.create(title="Chapter 2", course=self.course, priority=2)
        chapter3 = Chapter.objects.create(title="Chapter 3", course=self.course, priority=3)

        chapters = Chapter.objects.all()
        self.assertEqual(chapters[0], self.chapter)  # priority=0 (default)
        self.assertEqual(chapters[1], chapter2)
        self.assertEqual(chapters[2], chapter3)

    def test_chapter_total_time_property(self):
        """Test chapter total_time property."""
        # Chapter without episodes
        self.assertEqual(self.chapter.total_time, 0)

        # Chapter with episodes
        Episode.objects.create(title="Episode 1", chapter=self.chapter, estimated_time=30, is_active=True)
        Episode.objects.create(title="Episode 2", chapter=self.chapter, estimated_time=45, is_active=True)
        self.assertEqual(self.chapter.total_time, 75)  # 30 + 45


class EpisodeModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Programming", slug="programming", is_active=True)
        self.course = Course.objects.create(
            title="Python Basics",
            sub_title="Learn Python from scratch",
            description="A comprehensive Python course for beginners",
            author=self.user,
            category=self.category,
            price=100,
            slug="python-basics",
            is_active=True,
        )
        self.chapter = Chapter.objects.create(title="Introduction to Python", course=self.course)
        self.episode = Episode.objects.create(title="What is Python?", chapter=self.chapter, estimated_time=30, is_active=True)

    def test_episode_creation(self):
        """Test episode creation."""
        self.assertEqual(self.episode.title, "What is Python?")
        self.assertEqual(self.episode.chapter, self.chapter)
        self.assertEqual(self.episode.estimated_time, 30)
        self.assertTrue(self.episode.is_active)
        self.assertIsNotNone(self.episode.created_at)

    def test_episode_str_representation(self):
        """Test episode string representation."""
        self.assertEqual(str(self.episode), "What is Python?")

    def test_episode_ordering(self):
        """Test episode ordering by priority."""
        episode2 = Episode.objects.create(
            title="Episode 2", chapter=self.chapter, priority=2, estimated_time=45, is_active=True
        )
        episode3 = Episode.objects.create(
            title="Episode 3", chapter=self.chapter, priority=3, estimated_time=60, is_active=True
        )

        episodes = Episode.objects.all()
        self.assertEqual(episodes[0], self.episode)  # priority=0 (default)
        self.assertEqual(episodes[1], episode2)
        self.assertEqual(episodes[2], episode3)


class DiscountModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Programming", slug="programming", is_active=True)
        self.course = Course.objects.create(
            title="Python Basics",
            sub_title="Learn Python from scratch",
            description="A comprehensive Python course for beginners",
            author=self.user,
            category=self.category,
            price=100,
            slug="python-basics",
            is_active=True,
        )
        self.discount = Discount.objects.create(
            course=self.course, discount_type=Discount.DiscountType.PERCENT, discount_amount=20, is_active=True
        )

    def test_discount_creation(self):
        """Test discount creation."""
        self.assertEqual(self.discount.course, self.course)
        self.assertEqual(self.discount.discount_type, Discount.DiscountType.PERCENT)
        self.assertEqual(self.discount.discount_amount, 20)
        self.assertTrue(self.discount.is_active)
        self.assertIsNotNone(self.discount.created_at)

    def test_discount_str_representation(self):
        """Test discount string representation."""
        expected_str = f"Python Basics - {self.discount.get_discount_type_display()}: 20"
        self.assertEqual(str(self.discount), expected_str)

    def test_discount_validation_percent_exceeds_100(self):
        """Test discount validation for percent exceeding 100%."""
        discount = Discount(
            course=self.course, discount_type=Discount.DiscountType.PERCENT, discount_amount=150, is_active=True
        )
        with self.assertRaises(ValidationError):
            discount.clean()

    def test_discount_validation_value_exceeds_price(self):
        """Test discount validation for value exceeding course price."""
        discount = Discount(course=self.course, discount_type=Discount.DiscountType.VALUE, discount_amount=150, is_active=True)
        with self.assertRaises(ValidationError):
            discount.clean()


class FAQModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Programming", slug="programming", is_active=True)
        self.course = Course.objects.create(
            title="Python Basics",
            sub_title="Learn Python from scratch",
            description="A comprehensive Python course for beginners",
            author=self.user,
            category=self.category,
            price=100,
            slug="python-basics",
            is_active=True,
        )
        self.faq = FAQ.objects.create(
            question="What is Python?", answer="Python is a programming language.", course=self.course, priority=1
        )

    def test_faq_creation(self):
        """Test FAQ creation."""
        self.assertEqual(self.faq.question, "What is Python?")
        self.assertEqual(self.faq.answer, "Python is a programming language.")
        self.assertEqual(self.faq.course, self.course)
        self.assertEqual(self.faq.priority, 1)
        self.assertIsNotNone(self.faq.created_at)

    def test_faq_str_representation(self):
        """Test FAQ string representation."""
        self.assertEqual(str(self.faq), "FAQ for Python Basics: What is Python?...")

    def test_faq_ordering(self):
        """Test FAQ ordering by priority."""
        faq2 = FAQ.objects.create(
            question="What is the best IDE?", answer="PyCharm is a popular IDE.", course=self.course, priority=2
        )
        faq3 = FAQ.objects.create(
            question="How to install Python?", answer="Download from python.org", course=self.course, priority=3
        )

        faqs = FAQ.objects.all()
        self.assertEqual(faqs[0], faq3)  # priority=3 (highest)
        self.assertEqual(faqs[1], faq2)  # priority=2
        self.assertEqual(faqs[2], self.faq)  # priority=1 (lowest)


class FavoriteCourseModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Programming", slug="programming", is_active=True)
        self.course = Course.objects.create(
            title="Python Basics",
            sub_title="Learn Python from scratch",
            description="A comprehensive Python course for beginners",
            author=self.user,
            category=self.category,
            price=100,
            slug="python-basics",
            is_active=True,
        )
        self.favorite = FavoriteCourse.objects.create(user=self.user, course=self.course)

    def test_favorite_course_creation(self):
        """Test favorite course creation."""
        self.assertEqual(self.favorite.user, self.user)
        self.assertEqual(self.favorite.course, self.course)
        self.assertIsNotNone(self.favorite.created_at)

    def test_favorite_course_str_representation(self):
        """Test favorite course string representation."""
        expected_str = f"Favorite - User: {self.user.username}, Course: {self.course.title}"
        self.assertEqual(str(self.favorite), expected_str)

    def test_favorite_course_unique_constraint(self):
        """Test that users can't have duplicate favorites for the same course."""
        with self.assertRaises(Exception):
            FavoriteCourse.objects.create(user=self.user, course=self.course)
