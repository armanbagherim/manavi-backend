from django.contrib.contenttypes.fields import GenericRelation
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _
from tinymce.models import HTMLField

from core.models import BaseModel


class ProductDiscount(BaseModel):
    class DiscountType(models.TextChoices):
        PERCENT = "percent", _("Percent")
        VALUE = "value", _("Value")

    product = models.ForeignKey(
        "Product",
        verbose_name=_("Product"),
        on_delete=models.CASCADE,
        related_name="discounts",
    )
    discount_type = models.CharField(
        _("Discount Type"),
        max_length=10,
        choices=DiscountType.choices,
        default=DiscountType.PERCENT,
    )
    discount_amount = models.IntegerField(
        _("Discount Amount"), validators=[MinValueValidator(0)]
    )
    is_active = models.BooleanField(_("Is Active"), default=True)

    def clean(self):
        """Validate discount amount based on type."""
        super().clean()
        if (
            self.discount_type == self.DiscountType.PERCENT
            and self.discount_amount > 100
        ):
            raise ValidationError(
                {"discount_amount": _("Percent discount cannot exceed 100%.")}
            )
        if (
            self.discount_type == self.DiscountType.VALUE
            and self.discount_amount > self.product.price
        ):
            raise ValidationError(
                {
                    "discount_amount": _(
                        "Value discount cannot exceed the product price."
                    )
                }
            )

    def __str__(self):
        return f"{self.product.title} - {self.get_discount_type_display()}: {self.discount_amount}"

    class Meta:
        verbose_name = _("Product Discount")
        verbose_name_plural = _("Product Discounts")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["product"]),
            models.Index(fields=["discount_type"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["created_at"]),
        ]


class Category(BaseModel):
    title = models.CharField(_("Title"), max_length=255, db_index=True)
    parent = models.ForeignKey(
        "self",
        verbose_name=_("Parent"),
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="children",
    )
    is_active = models.BooleanField(_("Is Active"), default=True, db_index=True)
    slug = models.SlugField(_("Slug"), max_length=255, unique=True, blank=True)

    class Meta:
        verbose_name = _("Category")
        verbose_name_plural = _("Categories")
        ordering = ["title"]
        indexes = [
            models.Index(fields=["title"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["parent"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["title", "is_active"]),
            models.Index(fields=["parent", "is_active"]),
        ]

    def __str__(self):
        return self.title


class Product(BaseModel):
    class ProductType(models.TextChoices):
        PHYSICAL = "physical", _("Physical")
        DIGITAL = "digital", _("Digital")

    title = models.CharField(_("Title"), max_length=255, db_index=True)
    sub_title = models.CharField(_("Sub Title"), max_length=255, db_index=True)
    description = models.CharField(_("Description"), max_length=1000)
    rich_content = HTMLField(_("Rich Content"), null=True, blank=True)
    image = models.FileField(
        _("Image"),
        upload_to="products/",
        validators=[
            FileExtensionValidator(
                allowed_extensions=[
                    "jpg",
                    "jpeg",
                    "png",
                    "gif",
                    "webp",
                    "svg",
                ]
            )
        ],
    )
    is_active = models.BooleanField(_("Is Active"), default=True, db_index=True)
    type = models.CharField(
        _("Type"),
        max_length=20,
        choices=ProductType.choices,
        default=ProductType.PHYSICAL,
        db_index=True,
    )
    category = models.ForeignKey(
        Category,
        verbose_name=_("Category"),
        on_delete=models.CASCADE,
        related_name="products",
    )
    download_file = models.FileField(
        _("Download File"), upload_to="downloads/", null=True, blank=True
    )
    price = models.IntegerField(_("Price"), db_index=True)
    quantity = models.IntegerField(_("Quantity"), default=0, db_index=True)
    slug = models.SlugField(_("Slug"), max_length=255, unique=True, blank=True)

    comments = GenericRelation("base.Comment")

    class Meta:
        verbose_name = _("Product")
        verbose_name_plural = _("Products")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["title"]),
            models.Index(fields=["sub_title"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["type"]),
            models.Index(fields=["category"]),
            models.Index(fields=["price"]),
            models.Index(fields=["quantity"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["title", "is_active"]),
            models.Index(fields=["category", "is_active"]),
            models.Index(fields=["type", "is_active"]),
            models.Index(fields=["price", "is_active"]),
        ]

    def __str__(self):
        return self.title

    @property
    def is_digital(self):
        return self.type == self.ProductType.DIGITAL

    @property
    def is_physical(self):
        return self.type == self.ProductType.PHYSICAL

    @property
    def is_available(self):
        return self.is_active and (self.is_digital or self.quantity > 0)

    @property
    def is_free(self):
        return self.price is not None and self.price == 0

    @property
    def active_discount(self):
        """Get the active discount for this product."""
        return self.discounts.filter(is_active=True).first()

    @property
    def final_price(self):
        """
        Calculate final price after applying active discount.
        """
        if self.price is None:
            return None
        if self.price == 0:
            return 0

        discount = self.active_discount
        if not discount:
            return self.price

        if discount.discount_type == ProductDiscount.DiscountType.PERCENT:
            discount_amount = (self.price * discount.discount_amount) // 100
        else:  # VALUE
            discount_amount = discount.discount_amount

        # Ensure discount doesn't exceed price
        discount_amount = min(discount_amount, self.price)

        return self.price - discount_amount

    @property
    def has_discount(self):
        """Check if product has an active discount."""
        return self.active_discount is not None

    def decrease_quantity(self, amount):
        """
        Safely decrease product quantity by the specified amount.

        Args:
            amount (int): Amount to decrease

        Returns:
            bool: True if successful, False if insufficient quantity
        """
        if self.quantity >= amount:
            self.quantity -= amount
            self.save(update_fields=["quantity"])
            return True
        return False

    def increase_quantity(self, amount):
        """
        Increase product quantity by the specified amount.

        Args:
            amount (int): Amount to increase
        """
        self.quantity += amount
        self.save(update_fields=["quantity"])
