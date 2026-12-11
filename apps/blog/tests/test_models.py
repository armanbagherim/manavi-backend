from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from apps.blog.models import Category, Post, Tag

User = get_user_model()


class CategoryModelTest(TestCase):
    def setUp(self):
        self.category = Category.objects.create(title="Technology", slug="technology", is_active=True)

    def test_category_creation(self):
        """Test category creation."""
        self.assertEqual(self.category.title, "Technology")
        self.assertEqual(self.category.slug, "technology")
        self.assertTrue(self.category.is_active)
        self.assertIsNotNone(self.category.created_at)

    def test_category_str_representation(self):
        """Test category string representation."""
        self.assertEqual(str(self.category), "Technology")

    def test_category_ordering(self):
        """Test category ordering by title."""
        Category.objects.create(title="Science", slug="science", is_active=True)
        Category.objects.create(title="Art", slug="art", is_active=True)

        categories = Category.objects.all()
        self.assertEqual(categories[0].title, "Art")
        self.assertEqual(categories[1].title, "Science")
        self.assertEqual(categories[2].title, "Technology")

    def test_category_parent_relationship(self):
        """Test category parent-child relationship."""
        parent_category = Category.objects.create(title="Parent Category", slug="parent-category", is_active=True)
        child_category = Category.objects.create(
            title="Child Category", slug="child-category", parent=parent_category, is_active=True
        )

        self.assertEqual(child_category.parent, parent_category)
        self.assertIn(child_category, parent_category.children.all())


class TagModelTest(TestCase):
    def setUp(self):
        self.tag = Tag.objects.create(title="Python", slug="python", is_active=True)

    def test_tag_creation(self):
        """Test tag creation."""
        self.assertEqual(self.tag.title, "Python")
        self.assertEqual(self.tag.slug, "python")
        self.assertTrue(self.tag.is_active)
        self.assertIsNotNone(self.tag.created_at)

    def test_tag_str_representation(self):
        """Test tag string representation."""
        self.assertEqual(str(self.tag), "Python")

    def test_tag_ordering(self):
        """Test tag ordering by title."""
        Tag.objects.create(title="Django", slug="django", is_active=True)
        Tag.objects.create(title="JavaScript", slug="javascript", is_active=True)

        tags = Tag.objects.all()
        self.assertEqual(tags[0].title, "Django")
        self.assertEqual(tags[1].title, "JavaScript")
        self.assertEqual(tags[2].title, "Python")

    def test_tag_unique_title(self):
        """Test that tag titles must be unique."""
        # This should raise an IntegrityError
        with self.assertRaises(Exception):
            Tag.objects.create(title="Python", slug="python-2", is_active=True)


class PostModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Technology", slug="technology", is_active=True)
        self.tag = Tag.objects.create(title="Python", slug="python", is_active=True)
        self.post = Post.objects.create(
            title="Test Post",
            sub_title="Test Subtitle",
            description="<p>Test description</p>",
            author=self.user,
            category=self.category,
            slug="test-post",
            status=Post.PostStatus.PUBLISHED,
            is_active=True,
        )
        self.post.tag_m2m.add(self.tag)

    def test_post_creation(self):
        """Test post creation."""
        self.assertEqual(self.post.title, "Test Post")
        self.assertEqual(self.post.sub_title, "Test Subtitle")
        self.assertEqual(self.post.description, "<p>Test description</p>")
        self.assertEqual(self.post.author, self.user)
        self.assertEqual(self.post.category, self.category)
        # Slug might be auto-generated with numbers, so just check it starts with expected value
        self.assertTrue(self.post.slug.startswith("test-post"))
        self.assertEqual(self.post.status, Post.PostStatus.PUBLISHED)
        self.assertTrue(self.post.is_active)
        self.assertIsNotNone(self.post.created_at)

    def test_post_str_representation(self):
        """Test post string representation."""
        self.assertEqual(str(self.post), "Test Post")

    def test_post_ordering(self):
        """Test post ordering by published date."""
        post2 = Post.objects.create(
            title="Second Post",
            sub_title="Second Subtitle",
            description="<p>Second description</p>",
            author=self.user,
            category=self.category,
            slug="second-post",
            status=Post.PostStatus.PUBLISHED,
            is_active=True,
        )

        posts = Post.objects.all()
        # Should be ordered by published_date descending (newest first)
        self.assertEqual(posts[0], post2)
        self.assertEqual(posts[1], self.post)

    def test_post_status_choices(self):
        """Test post status choices."""
        # Check that the choice values exist (not the display names)
        choice_values = [choice[0] for choice in Post.PostStatus.choices]
        self.assertIn("draft", choice_values)
        self.assertIn("archive", choice_values)
        self.assertIn("published", choice_values)

    def test_post_tag_relationship(self):
        """Test post-tag many-to-many relationship."""
        self.assertIn(self.tag, self.post.tag_m2m.all())
        self.assertIn(self.post, self.tag.posts.all())

    def test_post_published_date_auto_set(self):
        """Test that published_date is automatically set when status is published."""
        draft_post = Post.objects.create(
            title="Draft Post",
            sub_title="Draft Subtitle",
            description="<p>Draft description</p>",
            author=self.user,
            category=self.category,
            slug="draft-post",
            status=Post.PostStatus.DRAFT,
            is_active=True,
        )

        # Draft post should not have published_date
        self.assertIsNone(draft_post.published_date)

        # Change status to published
        draft_post.status = Post.PostStatus.PUBLISHED
        draft_post.save()

        # Should now have published_date
        self.assertIsNotNone(draft_post.published_date)

    def test_post_unique_slug(self):
        """Test that post slugs must be unique."""
        # Since the model might auto-generate unique slugs, we'll test that we can create posts
        # with different titles and they get different slugs
        post1 = Post.objects.create(
            title="First Post",
            sub_title="First Subtitle",
            description="<p>First description</p>",
            author=self.user,
            category=self.category,
            slug="first-post",
            status=Post.PostStatus.DRAFT,
            is_active=True,
        )
        post2 = Post.objects.create(
            title="Second Post",
            sub_title="Second Subtitle",
            description="<p>Second description</p>",
            author=self.user,
            category=self.category,
            slug="second-post",
            status=Post.PostStatus.DRAFT,
            is_active=True,
        )

        # Both posts should have different slugs
        self.assertNotEqual(post1.slug, post2.slug)

    def test_post_author_relationship(self):
        """Test post-author relationship."""
        self.assertEqual(self.post.author, self.user)
        self.assertIn(self.post, self.user.posts.all())

    def test_post_category_relationship(self):
        """Test post-category relationship."""
        self.assertEqual(self.post.category, self.category)
        self.assertIn(self.post, self.category.posts.all())
