from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.shop.models import Category, Product, ProductDiscount

User = get_user_model()


class CategoryModelTest(TestCase):
    def setUp(self):
        self.category = Category.objects.create(title="Electronics", slug="electronics", is_active=True)

    def test_category_creation(self):
        """Test category creation."""
        self.assertEqual(self.category.title, "Electronics")
        self.assertEqual(self.category.slug, "electronics")
        self.assertTrue(self.category.is_active)
        self.assertIsNotNone(self.category.created_at)

    def test_category_str_representation(self):
        """Test category string representation."""
        self.assertEqual(str(self.category), "Electronics")

    def test_category_ordering(self):
        """Test category ordering by title."""
        Category.objects.create(title="Books", slug="books", is_active=True)
        Category.objects.create(title="Clothing", slug="clothing", is_active=True)

        categories = Category.objects.all()
        self.assertEqual(categories[0].title, "Books")
        self.assertEqual(categories[1].title, "Clothing")
        self.assertEqual(categories[2].title, "Electronics")

    def test_category_parent_relationship(self):
        """Test category parent-child relationship."""
        parent_category = Category.objects.create(title="Technology", slug="technology", is_active=True)
        child_category = Category.objects.create(
            title="Smartphones", slug="smartphones", parent=parent_category, is_active=True
        )

        self.assertEqual(child_category.parent, parent_category)
        self.assertIn(child_category, parent_category.children.all())


class ProductModelTest(TestCase):
    def setUp(self):
        self.category = Category.objects.create(title="Electronics", slug="electronics", is_active=True)
        self.product = Product.objects.create(
            title="iPhone 15",
            sub_title="Latest iPhone model",
            description="The newest iPhone with advanced features",
            category=self.category,
            type=Product.ProductType.PHYSICAL,
            price=1000,
            quantity=50,
            slug="iphone-15",
            is_active=True,
        )

    def test_product_creation(self):
        """Test product creation."""
        self.assertEqual(self.product.title, "iPhone 15")
        self.assertEqual(self.product.sub_title, "Latest iPhone model")
        self.assertEqual(self.product.description, "The newest iPhone with advanced features")
        self.assertEqual(self.product.category, self.category)
        self.assertEqual(self.product.type, Product.ProductType.PHYSICAL)
        self.assertEqual(self.product.price, 1000)
        self.assertEqual(self.product.quantity, 50)
        self.assertEqual(self.product.slug, "iphone-15")
        self.assertTrue(self.product.is_active)
        self.assertIsNotNone(self.product.created_at)

    def test_product_str_representation(self):
        """Test product string representation."""
        self.assertEqual(str(self.product), "iPhone 15")

    def test_product_type_properties(self):
        """Test product type properties."""
        # Physical product
        self.assertTrue(self.product.is_physical)
        self.assertFalse(self.product.is_digital)

        # Digital product
        digital_product = Product.objects.create(
            title="E-book",
            sub_title="Digital book",
            description="A digital book",
            category=self.category,
            type=Product.ProductType.DIGITAL,
            price=20,
            quantity=0,
            slug="e-book",
            is_active=True,
        )
        self.assertTrue(digital_product.is_digital)
        self.assertFalse(digital_product.is_physical)

    def test_product_availability(self):
        """Test product availability property."""
        # Physical product with quantity > 0
        self.assertTrue(self.product.is_available)

        # Physical product with quantity = 0
        self.product.quantity = 0
        self.product.save()
        self.assertFalse(self.product.is_available)

        # Digital product (always available regardless of quantity)
        digital_product = Product.objects.create(
            title="Digital Product",
            sub_title="Digital item",
            description="A digital product",
            category=self.category,
            type=Product.ProductType.DIGITAL,
            price=10,
            quantity=0,
            slug="digital-product",
            is_active=True,
        )
        self.assertTrue(digital_product.is_available)

    def test_product_is_free_property(self):
        """Test product is_free property."""
        # Product with price > 0
        self.assertFalse(self.product.is_free)

        # Free product
        free_product = Product.objects.create(
            title="Free Product",
            sub_title="Free item",
            description="A free product",
            category=self.category,
            type=Product.ProductType.DIGITAL,
            price=0,
            quantity=0,
            slug="free-product",
            is_active=True,
        )
        self.assertTrue(free_product.is_free)

    def test_product_has_discount_property(self):
        """Test product has_discount property."""
        # Product without discount
        self.assertFalse(self.product.has_discount)

        # Product with discount
        ProductDiscount.objects.create(
            product=self.product, discount_type=ProductDiscount.DiscountType.PERCENT, discount_amount=20, is_active=True
        )
        self.assertTrue(self.product.has_discount)

    def test_product_final_price_property(self):
        """Test product final_price property."""
        # Product without discount
        self.assertEqual(self.product.final_price, 1000)

        # Product with percent discount
        ProductDiscount.objects.create(
            product=self.product, discount_type=ProductDiscount.DiscountType.PERCENT, discount_amount=20, is_active=True
        )
        self.assertEqual(self.product.final_price, 800)  # 1000 - 20%

    def test_product_quantity_operations(self):
        """Test product quantity operations."""
        # Test decrease quantity
        self.assertTrue(self.product.decrease_quantity(10))
        self.assertEqual(self.product.quantity, 40)

        # Test decrease quantity with insufficient stock
        self.assertFalse(self.product.decrease_quantity(50))
        self.assertEqual(self.product.quantity, 40)  # Should not change

        # Test increase quantity
        self.product.increase_quantity(20)
        self.assertEqual(self.product.quantity, 60)


class ProductDiscountModelTest(TestCase):
    def setUp(self):
        self.category = Category.objects.create(title="Electronics", slug="electronics", is_active=True)
        self.product = Product.objects.create(
            title="iPhone 15",
            sub_title="Latest iPhone model",
            description="The newest iPhone with advanced features",
            category=self.category,
            type=Product.ProductType.PHYSICAL,
            price=1000,
            quantity=50,
            slug="iphone-15",
            is_active=True,
        )
        self.discount = ProductDiscount.objects.create(
            product=self.product, discount_type=ProductDiscount.DiscountType.PERCENT, discount_amount=20, is_active=True
        )

    def test_discount_creation(self):
        """Test discount creation."""
        self.assertEqual(self.discount.product, self.product)
        self.assertEqual(self.discount.discount_type, ProductDiscount.DiscountType.PERCENT)
        self.assertEqual(self.discount.discount_amount, 20)
        self.assertTrue(self.discount.is_active)
        self.assertIsNotNone(self.discount.created_at)

    def test_discount_str_representation(self):
        """Test discount string representation."""
        expected_str = f"iPhone 15 - {self.discount.get_discount_type_display()}: 20"
        self.assertEqual(str(self.discount), expected_str)

    def test_discount_validation_percent_exceeds_100(self):
        """Test discount validation for percent exceeding 100%."""
        discount = ProductDiscount(
            product=self.product, discount_type=ProductDiscount.DiscountType.PERCENT, discount_amount=150, is_active=True
        )
        with self.assertRaises(ValidationError):
            discount.clean()

    def test_discount_validation_value_exceeds_price(self):
        """Test discount validation for value exceeding product price."""
        discount = ProductDiscount(
            product=self.product, discount_type=ProductDiscount.DiscountType.VALUE, discount_amount=1500, is_active=True
        )
        with self.assertRaises(ValidationError):
            discount.clean()
