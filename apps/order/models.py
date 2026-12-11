from django.core.validators import MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _
from django_lifecycle import AFTER_UPDATE, BEFORE_SAVE, LifecycleModel, hook

from apps.payment.choice import SERVICE_TO_PAYMENT_METHOD
from core.models import BaseModel


class Discount(BaseModel):
    """
    Discount model for applying discounts to orders
    """

    class DiscountType(models.TextChoices):
        PERCENT = "percent", _("Percent")
        VALUE = "value", _("Value")

    user = models.ForeignKey(
        "account.User", verbose_name=_("User"), on_delete=models.CASCADE, null=True, blank=True, related_name="discounts"
    )
    discount_code = models.CharField(
        _("Discount Code"),
        max_length=50,
        unique=True,
        db_index=True,
        help_text=_("Unique code for the discount (e.g., SUMMER20, NEWUSER10)"),
    )
    value = models.IntegerField(_("Value"), validators=[MinValueValidator(0)])
    type = models.CharField(
        _("Type"), max_length=10, choices=DiscountType.choices, default=DiscountType.PERCENT, db_index=True
    )
    quantity = models.IntegerField(_("Quantity"), default=0, validators=[MinValueValidator(0)], db_index=True)
    is_active = models.BooleanField(_("Is Active"), default=True, db_index=True)

    class Meta:
        verbose_name = _("Discount")
        verbose_name_plural = _("Discounts")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user"]),
            models.Index(fields=["discount_code"]),
            models.Index(fields=["type"]),
            models.Index(fields=["quantity"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["user", "is_active"]),
            models.Index(fields=["type", "is_active"]),
            models.Index(fields=["discount_code", "is_active"]),
        ]

    def __str__(self):
        return f"{self.discount_code} - {self.get_type_display()}: {self.value}"

    def clean(self):
        """Validate discount code format"""
        super().clean()
        if self.discount_code:
            # Convert to uppercase and remove spaces
            self.discount_code = self.discount_code.upper().strip()

            # Check if code contains only alphanumeric characters and hyphens
            if not self.discount_code.replace("-", "").isalnum():
                raise models.ValidationError(
                    {"discount_code": _("Discount code can only contain letters, numbers, and hyphens.")}
                )

            # Check minimum length
            if len(self.discount_code) < 3:
                raise models.ValidationError({"discount_code": _("Discount code must be at least 3 characters long.")})


class Basket(LifecycleModel, BaseModel):
    """
    Shopping basket model for users (both authenticated and anonymous)
    """

    user = models.ForeignKey(
        "account.User",
        verbose_name=_("User"),
        on_delete=models.CASCADE,
        related_name="baskets",
        db_index=True,
        null=True,
        blank=True,
        help_text=_("User for authenticated baskets. Leave empty for anonymous users."),
    )
    session_id = models.CharField(
        max_length=255,
        verbose_name=_("Session ID"),
        db_index=True,
        null=True,
        blank=True,
        help_text=_("Session ID for anonymous users. Required when user is not set."),
    )
    is_active = models.BooleanField(_("Is Active"), default=True, db_index=True)

    class Meta:
        verbose_name = _("Basket")
        verbose_name_plural = _("Baskets")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user"]),
            models.Index(fields=["session_id"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["user", "is_active"]),
            models.Index(fields=["session_id", "is_active"]),
        ]

    def __str__(self):
        if self.user:
            return f"Basket for {self.user.username}"
        else:
            return f"Anonymous basket ({self.session_id})"

    def clean(self):
        """Validate that either user or session_id is provided"""
        super().clean()
        if not self.user and not self.session_id:
            raise models.ValidationError(_("Either user or session_id must be provided."))
        if self.user and self.session_id:
            raise models.ValidationError(_("Cannot set both user and session_id."))

    @property
    def total_items(self):
        """Return total number of items in basket"""
        return self.items.aggregate(total=models.Sum("quantity"))["total"] or 0

    @property
    def total_price(self):
        """Return total price of all items in basket"""
        total = 0
        for item in self.items.all():
            if item.product:
                total += item.product.final_price * item.quantity
            elif item.course:
                total += item.course.final_price * item.quantity
        return total

    @property
    def is_all_digital(self):
        """Check if all items in the basket are digital (courses or digital products)"""
        if not self.items.exists():
            return False

        return all(not (item.product and not item.product.is_digital) for item in self.items.all())

    @classmethod
    def get_or_create_basket(cls, user=None, session_id=None):
        """
        Get or create a basket for a user or session.

        Args:
            user: Authenticated user (optional)
            session_id: Session ID for anonymous users (optional)

        Returns:
            tuple: (basket, created)
        """
        if user:
            basket, created = cls.objects.get_or_create(user=user, is_active=True, defaults={"is_active": True})
        elif session_id:
            basket, created = cls.objects.get_or_create(session_id=session_id, is_active=True, defaults={"is_active": True})
        else:
            raise ValueError("Either user or session_id must be provided")

        return basket, created

    def assign_to_user(self, user):
        """
        Assign an anonymous basket to a user (e.g., after login)

        Args:
            user: User to assign the basket to
        """
        if self.user:
            raise ValueError("Basket is already assigned to a user")

        self.user = user
        self.session_id = None
        self.save()

    @hook(BEFORE_SAVE)
    def validate_basket_ownership(self):
        """
        Lifecycle hook: Validate basket has either user or session_id before saving
        """
        if not self.user and not self.session_id:
            raise models.ValidationError(_("Either user or session_id must be provided."))
        if self.user and self.session_id:
            raise models.ValidationError(_("Cannot set both user and session_id."))

    @hook(AFTER_UPDATE, when="user", has_changed=True)
    def on_user_assigned(self):
        """
        Lifecycle hook: When a user is assigned to a basket (login scenario)
        """
        if self.user and self.session_id:
            # Clear session_id when user is assigned
            self.session_id = None
            # Note: We don't save here to avoid infinite loops
            # The session_id will be cleared in the assign_to_user method


class BasketItem(BaseModel):
    """
    Individual items in a shopping basket
    """

    class ItemType(models.IntegerChoices):
        COURSE = 1, _("Course")
        PRODUCT = 2, _("Product")

    basket = models.ForeignKey(Basket, verbose_name=_("Basket"), on_delete=models.CASCADE, related_name="items", db_index=True)
    product = models.ForeignKey(
        "shop.Product", verbose_name=_("Product"), on_delete=models.CASCADE, null=True, blank=True, related_name="basket_items"
    )
    course = models.ForeignKey(
        "courses.Course",
        verbose_name=_("Course"),
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="basket_items",
    )
    type_item = models.IntegerField(_("Item Type"), choices=ItemType.choices, db_index=True)
    quantity = models.IntegerField(_("Quantity"), default=1, validators=[MinValueValidator(1)], db_index=True)

    class Meta:
        verbose_name = _("Basket Item")
        verbose_name_plural = _("Basket Items")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["basket"]),
            models.Index(fields=["product"]),
            models.Index(fields=["course"]),
            models.Index(fields=["type_item"]),
            models.Index(fields=["quantity"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["basket", "type_item"]),
        ]
        unique_together = [
            ("basket", "product"),
            ("basket", "course"),
        ]

    def __str__(self):
        if self.product:
            return f"{self.product.title} in {self.basket}"
        elif self.course:
            return f"{self.course.title} in {self.basket}"
        return f"Item in {self.basket}"

    def clean(self):
        """Validate that either product or course is set, not both"""
        super().clean()
        if not self.product and not self.course:
            raise models.ValidationError(_("Either product or course must be set."))
        if self.product and self.course:
            raise models.ValidationError(_("Cannot set both product and course."))

    @property
    def item_price(self):
        """Return the price of the item"""
        if self.product:
            return self.product.final_price
        elif self.course:
            return self.course.final_price
        return 0

    @property
    def total_price(self):
        """Return total price for this item (price * quantity)"""
        return self.item_price * self.quantity


class Order(LifecycleModel, BaseModel):
    """
    Order model for completed purchases
    """

    class OrderStatus(models.IntegerChoices):
        PENDING = 0, _("Pending")
        CONFIRMED = 1, _("Confirmed")
        PROCESSING = 2, _("Processing")
        SHIPPED = 3, _("Shipped")
        DELIVERED = 4, _("Delivered")
        CANCELLED = 5, _("Cancelled")
        REFUNDED = 6, _("Refunded")

    user = models.ForeignKey(
        "account.User", verbose_name=_("User"), on_delete=models.CASCADE, related_name="orders", db_index=True
    )
    address = models.ForeignKey(
        "account.Address",
        verbose_name=_("Delivery Address"),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )
    shipping = models.ForeignKey(
        "base.Shipping",
        verbose_name=_("Shipping Method"),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )
    price = models.IntegerField(_("Price"), validators=[MinValueValidator(0)], db_index=True)
    discount = models.ForeignKey(
        Discount, verbose_name=_("Discount"), on_delete=models.SET_NULL, null=True, blank=True, related_name="orders"
    )
    total_price = models.IntegerField(_("Total Price"), validators=[MinValueValidator(0)], db_index=True)
    status = models.IntegerField(_("Status"), choices=OrderStatus.choices, default=OrderStatus.PENDING, db_index=True)
    tracking_number = models.CharField(_("Tracking Number"), max_length=100, blank=True, null=True)
    notes = models.TextField(_("Notes"), blank=True)
    payment_method = models.CharField(
        _("Payment Method"),
        max_length=50,
        choices=[(v, k) for k, v in SERVICE_TO_PAYMENT_METHOD.items()],
        default="zarinpal",
        db_index=True,
    )

    class Meta:
        verbose_name = _("Order")
        verbose_name_plural = _("Orders")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user"]),
            models.Index(fields=["address"]),
            models.Index(fields=["shipping"]),
            models.Index(fields=["price"]),
            models.Index(fields=["total_price"]),
            models.Index(fields=["status"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["user", "status"]),
            models.Index(fields=["status", "created_at"]),
        ]

    def __str__(self):
        return f"Order {self.id} - {self.user.username}"

    @property
    def discount_amount(self):
        """Return the discount amount applied"""
        if self.discount:
            if self.discount.type == Discount.DiscountType.PERCENT:
                return int(self.price * self.discount.value / 100)
            else:
                return self.discount.value
        return 0

    @property
    def items_count(self):
        """Return total number of items in order"""
        return self.items.aggregate(total=models.Sum("quantity"))["total"] or 0

    @property
    def is_all_digital(self):
        """Check if all items in the order are digital (courses or digital products)"""
        if not self.items.exists():
            return False

        return all(not (item.product and not item.product.is_digital) for item in self.items.all())

    @hook(BEFORE_SAVE)
    def auto_update_status(self):
        """
        Lifecycle hook: Automatically update order status based on total price and digital items
        """
        if not self.pk:
            return

        # If total price is zero, set status to CONFIRMED
        if 0 <= self.total_price <= 1000:
            self.status = self.OrderStatus.CONFIRMED

        # If order is confirmed and all items are digital, set status to DELIVERED
        if self.status == self.OrderStatus.CONFIRMED and self.is_all_digital:
            self.status = self.OrderStatus.DELIVERED

    @hook(AFTER_UPDATE, when="status", has_changed=True)
    def on_status_changed(self):
        """
        Lifecycle hook: Handle quantity changes based on status transitions

        Quantity Management Rules:
        - PENDING: No inventory impact (reserved but not confirmed)
        - CONFIRMED/PROCESSING/SHIPPED/DELIVERED: Decrease inventory (confirmed purchase)
        - CANCELLED/REFUNDED: Increase inventory (restore stock)

        Transitions:
        - PENDING → CONFIRMED+: Decrease quantities
        - CONFIRMED+ → PENDING/CANCELLED/REFUNDED: Increase quantities
        - Only affects physical products (digital products have unlimited supply)
        """
        # Get the previous status using django_lifecycle's initial_value method
        previous_status = self.initial_value("status")

        # Statuses that decrease inventory (when moving from PENDING to higher status)
        decrease_statuses = [
            self.OrderStatus.CONFIRMED,
            self.OrderStatus.PROCESSING,
            self.OrderStatus.SHIPPED,
            self.OrderStatus.DELIVERED,
        ]

        # Statuses that increase inventory (when moving to these statuses)
        increase_statuses = [self.OrderStatus.PENDING, self.OrderStatus.CANCELLED, self.OrderStatus.REFUNDED]

        # Decrease quantities when moving from PENDING to higher status
        if previous_status == self.OrderStatus.PENDING and self.status in decrease_statuses:
            for item in self.items.all():
                if item.product and item.product.is_physical:
                    item.product.decrease_quantity(item.quantity)

        # Increase quantities when moving to PENDING, CANCELLED, or REFUNDED
        elif previous_status in decrease_statuses and self.status in increase_statuses:
            for item in self.items.all():
                if item.product and item.product.is_physical:
                    item.product.increase_quantity(item.quantity)

        # Deactivate user's basket when order status changes from PENDING to any other status
        if previous_status == self.OrderStatus.PENDING and self.status != self.OrderStatus.PENDING:
            try:
                basket = Basket.objects.get(user=self.user, is_active=True)
                basket.is_active = False
                basket.save(update_fields=["is_active"])
            except Basket.DoesNotExist:
                # Basket might already be deactivated or doesn't exist
                pass

    def cancel_order(self):
        """
        Cancel the order.
        Only works for orders that haven't been delivered yet.
        Quantity restoration is handled by the status change hook.
        """
        if self.status in [self.OrderStatus.DELIVERED, self.OrderStatus.SHIPPED]:
            raise ValueError(_("Cannot cancel an order that has been shipped or delivered."))

        # Update order status (quantity restoration handled by status change hook)
        self.status = self.OrderStatus.CANCELLED
        self.save(update_fields=["status"])

    @classmethod
    def get_waiting_to_complete_and_pending_payment(cls, user):
        """
        Get orders that are waiting for payment completion.
        Returns orders with PENDING status that have items and total_price > 0.
        """
        return cls.objects.filter(user=user, status=cls.OrderStatus.PENDING, total_price__gt=0).prefetch_related("items")

    def set_payment_method(self, payment_method):
        """
        Set the payment method for the order.
        """
        from apps.payment.choice import SERVICE_TO_PAYMENT_METHOD

        if payment_method not in SERVICE_TO_PAYMENT_METHOD.values():
            raise ValueError(_("Invalid payment method"))

        self.payment_method = payment_method
        self.save(update_fields=["payment_method"])


class ShippingInformation(BaseModel):
    """
    Shipping information model for orders
    """

    order = models.OneToOneField(Order, verbose_name=_("Order"), on_delete=models.CASCADE, related_name="shipping_information")
    full_name = models.CharField(_("Full Name"), max_length=255)
    phone_number = models.CharField(_("Phone Number"), max_length=20)
    email = models.CharField(_("Email"), max_length=255, blank=True, null=True)
    city = models.ForeignKey(
        "base.City", verbose_name=_("City"), on_delete=models.CASCADE, related_name="shipping_informations"
    )
    province = models.ForeignKey(
        "base.Province", verbose_name=_("Province"), on_delete=models.CASCADE, related_name="shipping_informations"
    )
    address_text = models.TextField(_("Address"))
    postal_code = models.CharField(_("Postal Code"), max_length=10)

    class Meta:
        verbose_name = _("Shipping Information")
        verbose_name_plural = _("Shipping Information")
        indexes = [
            models.Index(fields=["order"]),
            models.Index(fields=["city"]),
            models.Index(fields=["province"]),
            models.Index(fields=["phone_number"]),
            models.Index(fields=["email"]),
        ]

    def __str__(self):
        return f"Shipping Info for Order {self.order.id} - {self.full_name}"

    def clean(self):
        """Validate that city belongs to the selected province"""
        super().clean()
        if self.city and self.province and self.city.province != self.province:
            raise models.ValidationError({"city": _("Selected city does not belong to the selected province.")})


class OrderItem(BaseModel):
    """
    Individual items in an order
    """

    class ItemType(models.IntegerChoices):
        COURSE = 1, _("Course")
        PRODUCT = 2, _("Product")

    order = models.ForeignKey(Order, verbose_name=_("Order"), on_delete=models.CASCADE, related_name="items", db_index=True)
    product = models.ForeignKey(
        "shop.Product", verbose_name=_("Product"), on_delete=models.CASCADE, null=True, blank=True, related_name="order_items"
    )
    course = models.ForeignKey(
        "courses.Course", verbose_name=_("Course"), on_delete=models.CASCADE, null=True, blank=True, related_name="order_items"
    )
    price = models.IntegerField(_("Price"), validators=[MinValueValidator(0)], db_index=True)
    discount = models.ForeignKey(
        Discount, verbose_name=_("Discount"), on_delete=models.SET_NULL, null=True, blank=True, related_name="order_items"
    )
    total_price = models.IntegerField(_("Total Price"), validators=[MinValueValidator(0)], db_index=True)
    type_item = models.IntegerField(_("Item Type"), choices=ItemType.choices, db_index=True)
    quantity = models.IntegerField(_("Quantity"), default=1, validators=[MinValueValidator(1)], db_index=True)

    class Meta:
        verbose_name = _("Order Item")
        verbose_name_plural = _("Order Items")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["order"]),
            models.Index(fields=["product"]),
            models.Index(fields=["course"]),
            models.Index(fields=["price"]),
            models.Index(fields=["total_price"]),
            models.Index(fields=["type_item"]),
            models.Index(fields=["quantity"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["order", "type_item"]),
        ]

    def __str__(self):
        if self.product:
            return f"{self.product.title} in Order {self.order.id}"
        elif self.course:
            return f"{self.course.title} in Order {self.order.id}"
        return f"Item in Order {self.order.id}"

    def clean(self):
        """Validate that either product or course is set, not both"""
        super().clean()
        if not self.product and not self.course:
            raise models.ValidationError(_("Either product or course must be set."))
        if self.product and self.course:
            raise models.ValidationError(_("Cannot set both product and course."))
