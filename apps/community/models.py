from django.core.validators import FileExtensionValidator
from django.db import models, transaction
from django.db.models import Sum
from django.utils.translation import gettext_lazy as _

from apps.payment.choice import TRANSACTION_TYPE_DONATION, TRANSACTION_TYPE_TICKET
from apps.payment.models import PaymentRequest, Transaction
from core.models import BaseModel

from .utils import build_qr_image_file, generate_ticket_code


class OnlineSession(BaseModel):
    """جلسات آنلاین صبحگاهی و عصرگاهی (رایگان)"""

    class SessionType(models.TextChoices):
        MORNING = "morning", _("Morning")
        EVENING = "evening", _("Evening")
        OTHER = "other", _("Other")

    class WeekDay(models.IntegerChoices):
        SATURDAY = 0, _("Saturday")
        SUNDAY = 1, _("Sunday")
        MONDAY = 2, _("Monday")
        TUESDAY = 3, _("Tuesday")
        WEDNESDAY = 4, _("Wednesday")
        THURSDAY = 5, _("Thursday")
        FRIDAY = 6, _("Friday")

    title = models.CharField(_("Title"), max_length=255)
    session_type = models.CharField(
        _("Session Type"), max_length=20, choices=SessionType.choices, default=SessionType.OTHER
    )
    description = models.TextField(_("Description"), blank=True)
    meeting_url = models.URLField(_("Meeting URL"), blank=True)
    schedule_day = models.PositiveSmallIntegerField(
        _("Schedule Day"), choices=WeekDay.choices, null=True, blank=True
    )
    schedule_time = models.TimeField(_("Schedule Time"), null=True, blank=True)
    capacity = models.PositiveIntegerField(
        _("Capacity"), null=True, blank=True, help_text=_("Leave empty for unlimited")
    )
    start_date = models.DateField(_("Start Date"), null=True, blank=True)
    end_date = models.DateField(_("End Date"), null=True, blank=True)
    is_active = models.BooleanField(_("Is Active"), default=True)

    class Meta:
        verbose_name = _("Online Session")
        verbose_name_plural = _("Online Sessions")
        ordering = ["schedule_day", "schedule_time", "-created_at"]

    def __str__(self):
        return self.title

    @property
    def registered_count(self):
        return self.registrations.filter(status=SessionRegistration.Status.ACTIVE).count()

    @property
    def is_full(self):
        if not self.capacity:
            return False
        return self.registered_count >= self.capacity


class SessionRegistration(BaseModel):
    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        CANCELLED = "cancelled", _("Cancelled")

    session = models.ForeignKey(
        OnlineSession, verbose_name=_("Session"), on_delete=models.CASCADE, related_name="registrations"
    )
    user = models.ForeignKey(
        "account.User", verbose_name=_("User"), on_delete=models.CASCADE, related_name="session_registrations"
    )
    status = models.CharField(
        _("Status"), max_length=20, choices=Status.choices, default=Status.ACTIVE, db_index=True
    )
    attended_at = models.DateTimeField(_("Attended At"), null=True, blank=True)

    class Meta:
        verbose_name = _("Session Registration")
        verbose_name_plural = _("Session Registrations")
        unique_together = ["session", "user"]

    def __str__(self):
        return f"{self.user} - {self.session}"


class GratitudePost(BaseModel):
    """دیوار شکرگزاری - متن و فایل صوتی کاربران"""

    class Category(models.TextChoices):
        GENERAL = "general", _("General")
        FAMILY = "family", _("Family")
        WORK = "work", _("Work")
        HEALTH = "health", _("Health")
        SPIRITUAL = "spiritual", _("Spiritual")
        OTHER = "other", _("Other")

    user = models.ForeignKey(
        "account.User", verbose_name=_("User"), on_delete=models.CASCADE, related_name="gratitude_posts"
    )
    text = models.TextField(_("Text"), blank=True)
    audio = models.FileField(
        _("Audio"),
        upload_to="gratitude-wall/audio/",
        null=True,
        blank=True,
        validators=[FileExtensionValidator(allowed_extensions=["mp3", "wav", "ogg", "m4a", "aac", "webm"])],
    )
    is_anonymous = models.BooleanField(_("Is Anonymous"), default=False)
    display_name = models.CharField(_("Display Name"), max_length=150, blank=True)
    category = models.CharField(
        _("Category"), max_length=20, choices=Category.choices, default=Category.GENERAL, db_index=True
    )
    is_approved = models.BooleanField(_("Is Approved"), default=False, db_index=True)
    is_active = models.BooleanField(_("Is Active"), default=True)

    class Meta:
        verbose_name = _("Gratitude Post")
        verbose_name_plural = _("Gratitude Posts")
        ordering = ["-created_at"]

    def __str__(self):
        return f"Gratitude #{self.pk} by {self.user}"

    @property
    def likes_count(self):
        return self.reactions.filter(reaction=GratitudeReaction.Reaction.LIKE).count()

    @property
    def dislikes_count(self):
        return self.reactions.filter(reaction=GratitudeReaction.Reaction.DISLIKE).count()

    @property
    def reposts_count(self):
        return self.reposts.count()

    @property
    def replies_count(self):
        return self.replies.filter(is_approved=True).count()


class GratitudeReaction(BaseModel):
    """واکنش کاربران به پستهای شکرگزاری"""

    class Reaction(models.TextChoices):
        LIKE = "like", _("Like")
        DISLIKE = "dislike", _("Dislike")

    user = models.ForeignKey(
        "account.User", verbose_name=_("User"), on_delete=models.CASCADE, related_name="gratitude_reactions"
    )
    post = models.ForeignKey(
        GratitudePost, verbose_name=_("Post"), on_delete=models.CASCADE, related_name="reactions"
    )
    reaction = models.CharField(
        _("Reaction"), max_length=10, choices=Reaction.choices, default=Reaction.LIKE, db_index=True
    )

    class Meta:
        verbose_name = _("Gratitude Reaction")
        verbose_name_plural = _("Gratitude Reactions")
        unique_together = ["user", "post"]

    def __str__(self):
        return f"{self.user} - {self.post_id} ({self.reaction})"


class GratitudeRepost(BaseModel):
    """بازنشر پست شکرگزاری توسط کاربران"""

    user = models.ForeignKey(
        "account.User", verbose_name=_("User"), on_delete=models.CASCADE, related_name="gratitude_reposts"
    )
    post = models.ForeignKey(
        GratitudePost, verbose_name=_("Post"), on_delete=models.CASCADE, related_name="reposts"
    )

    class Meta:
        verbose_name = _("Gratitude Repost")
        verbose_name_plural = _("Gratitude Reposts")
        unique_together = ["user", "post"]

    def __str__(self):
        return f"{self.user} - {self.post_id}"


class GratitudeReply(BaseModel):
    """پاسخ کاربران به پستهای شکرگزاری"""

    user = models.ForeignKey(
        "account.User", verbose_name=_("User"), on_delete=models.CASCADE, related_name="gratitude_replies"
    )
    post = models.ForeignKey(
        GratitudePost, verbose_name=_("Post"), on_delete=models.CASCADE, related_name="replies"
    )
    content = models.TextField(_("Content"))
    is_approved = models.BooleanField(_("Is Approved"), default=True, db_index=True)

    class Meta:
        verbose_name = _("Gratitude Reply")
        verbose_name_plural = _("Gratitude Replies")
        ordering = ["created_at"]

    def __str__(self):
        return f"Reply #{self.pk} by {self.user}"


class DonationCampaign(BaseModel):
    """کمپینهای حمایت مالی"""

    name = models.CharField(_("Name"), max_length=255)
    description = models.TextField(_("Description"), blank=True)
    target_amount = models.DecimalField(
        _("Target Amount"), max_digits=14, decimal_places=0, null=True, blank=True
    )
    image = models.ImageField(_("Image"), upload_to="donation-campaigns/", null=True, blank=True)
    is_active = models.BooleanField(_("Is Active"), default=True, db_index=True)

    class Meta:
        verbose_name = _("Donation Campaign")
        verbose_name_plural = _("Donation Campaigns")
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    @property
    def raised_amount(self):
        total = self.donations.filter(status=Donation.Status.SUCCESSFUL).aggregate(total=Sum("amount"))
        return total["total"] or 0

    @property
    def progress_percent(self):
        if self.target_amount is None or self.target_amount <= 0:
            return None
        percent = float(self.raised_amount) / float(self.target_amount) * 100
        return round(min(percent, 100), 2)


class Donation(BaseModel):
    """حمایت مالی کاربران"""

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        SUCCESSFUL = "successful", _("Successful")
        FAILED = "failed", _("Failed")

    user = models.ForeignKey(
        "account.User", verbose_name=_("User"), on_delete=models.CASCADE, related_name="donations"
    )
    amount = models.DecimalField(_("Amount"), max_digits=12, decimal_places=0)
    note = models.CharField(_("Note"), max_length=500, blank=True)
    campaign = models.ForeignKey(
        DonationCampaign,
        verbose_name=_("Campaign"),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="donations",
    )
    status = models.CharField(
        _("Status"), max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    transaction = models.OneToOneField(
        Transaction,
        verbose_name=_("Transaction"),
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="donation",
    )

    class Meta:
        verbose_name = _("Donation")
        verbose_name_plural = _("Donations")
        ordering = ["-created_at"]

    def __str__(self):
        return f"Donation {self.amount} by {self.user}"


class DonationPaymentRequest(PaymentRequest):
    donation = models.OneToOneField(
        Donation,
        verbose_name=_("Donation"),
        on_delete=models.CASCADE,
        related_name="payment_request",
    )

    class Meta:
        verbose_name = _("Donation Pay Request")
        verbose_name_plural = _("Donation Pay Requests")

    def get_pay_type(self):
        return TRANSACTION_TYPE_DONATION

    def get_amount(self):
        return self.donation.amount if self.donation else None

    def successful_request(self):
        if not self.donation:
            return
        self.donation.status = Donation.Status.SUCCESSFUL
        self.donation.save(update_fields=["status"])
        self.is_accepted = True
        self.save(update_fields=["is_accepted"])

    def unsuccessful_request(self):
        if not self.donation:
            return
        self.donation.status = Donation.Status.FAILED
        self.donation.save(update_fields=["status"])
        self.is_accepted = False
        self.save(update_fields=["is_accepted"])


class EventPageHero(BaseModel):
    """بنر بالای صفحهٔ همایش‌ها (قابل تنظیم از ادمین)"""

    title = models.CharField(_("Title"), max_length=255, blank=True)
    description = models.TextField(_("Description"), blank=True)
    image = models.ImageField(_("Image"), upload_to="events/hero/", null=True, blank=True)
    is_visible = models.BooleanField(_("Is Visible"), default=True)

    class Meta:
        verbose_name = _("Event Page Hero")
        verbose_name_plural = _("Event Page Heroes")
        ordering = ["-created_at"]

    def __str__(self):
        return self.title or "Event Page Hero"


class Event(BaseModel):
    """همایش‌ها و رویدادها"""

    class EventType(models.TextChoices):
        ONLINE = "online", _("Online")
        IN_PERSON = "in_person", _("In Person")
        HYBRID = "hybrid", _("Hybrid")

    title = models.CharField(_("Title"), max_length=255)
    description = models.TextField(_("Description"), blank=True)
    image = models.ImageField(_("Image"), upload_to="events/", null=True, blank=True)
    event_type = models.CharField(
        _("Event Type"), max_length=20, choices=EventType.choices, default=EventType.ONLINE
    )
    event_date = models.DateTimeField(_("Event Date"))
    end_date = models.DateTimeField(_("End Date"), null=True, blank=True)
    online_url = models.URLField(_("Online URL"), blank=True)
    address = models.CharField(_("Address"), max_length=500, blank=True)
    capacity = models.PositiveIntegerField(_("Capacity"), null=True, blank=True)
    seats_enabled = models.BooleanField(_("Seats Enabled"), default=False)
    total_seats = models.PositiveIntegerField(_("Total Seats"), null=True, blank=True)
    price = models.DecimalField(
        _("Price"), max_digits=12, decimal_places=0, default=0, help_text=_("0 means free")
    )
    is_active = models.BooleanField(_("Is Active"), default=True)

    class Meta:
        verbose_name = _("Event")
        verbose_name_plural = _("Events")
        ordering = ["event_date"]

    def __str__(self):
        return self.title

    @property
    def registered_count(self):
        return self.tickets.filter(status=EventTicket.Status.ACTIVE).count()

    @property
    def effective_seats_enabled(self):
        # Paid events with a capacity always offer numbered seat reservation,
        # even when the admin did not flip the seats flag.
        return self.seats_enabled or (not self.is_free and bool(self.capacity))

    @property
    def effective_total_seats(self):
        if not self.effective_seats_enabled:
            return None
        return self.total_seats or self.capacity

    @property
    def seat_capacity(self):
        return self.effective_total_seats or self.capacity

    @property
    def is_full(self):
        capacity = self.seat_capacity
        if not capacity:
            return False
        return self.registered_count >= capacity

    @property
    def available_seats(self):
        total = self.effective_total_seats
        if not total:
            return None
        return max(total - self.registered_count, 0)

    @property
    def is_free(self):
        return self.price == 0


class EventTicket(BaseModel):
    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        ACTIVE = "active", _("Active")
        CANCELLED = "cancelled", _("Cancelled")

    event = models.ForeignKey(
        Event, verbose_name=_("Event"), on_delete=models.CASCADE, related_name="tickets"
    )
    user = models.ForeignKey(
        "account.User", verbose_name=_("User"), on_delete=models.CASCADE, related_name="event_tickets"
    )
    status = models.CharField(
        _("Status"), max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    transaction = models.OneToOneField(
        Transaction,
        verbose_name=_("Transaction"),
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="event_ticket",
    )
    seat_number = models.CharField(_("Seat Number"), max_length=50, blank=True)
    group_leader = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE, related_name="group_members")
    ticket_code = models.CharField(_("Ticket Code"), max_length=64, blank=True, default="", db_index=True)
    qr_image = models.ImageField(_("QR Image"), upload_to="event-tickets/qr/", null=True, blank=True)
    checked_in_at = models.DateTimeField(_("Checked In At"), null=True, blank=True)

    class Meta:
        verbose_name = _("Event Ticket")
        verbose_name_plural = _("Event Tickets")

    def __str__(self):
        return f"Ticket for {self.user} - {self.event}"

    @property
    def is_checked_in(self):
        return self.checked_in_at is not None

    def ensure_ticket_code(self):
        """Create a code on demand so pre-existing tickets need no backfill."""
        if not self.ticket_code:
            self.ticket_code = generate_ticket_code()
            self.save(update_fields=["ticket_code"])
        return self.ticket_code

    def ensure_qr_image(self):
        """Create the QR PNG on demand so pre-existing tickets need no backfill."""
        code = self.ensure_ticket_code()
        if not self.qr_image:
            self.qr_image.save(f"{code}.png", build_qr_image_file(code), save=False)
            self.save(update_fields=["qr_image"])
        return self.qr_image

    def ensure_ticket_identity(self):
        self.ensure_ticket_code()
        self.ensure_qr_image()


class EventTicketPaymentRequest(PaymentRequest):
    ticket = models.OneToOneField(
        EventTicket,
        verbose_name=_("Ticket"),
        on_delete=models.CASCADE,
        related_name="payment_request",
    )
    group_amount = models.DecimalField(max_digits=12, decimal_places=0, null=True, blank=True)
    payment_url = models.URLField(max_length=1000, blank=True)

    class Meta:
        verbose_name = _("Event Ticket Pay Request")
        verbose_name_plural = _("Event Ticket Pay Requests")

    def get_pay_type(self):
        return TRANSACTION_TYPE_TICKET

    def get_amount(self):
        return self.group_amount if self.group_amount is not None else (self.ticket.event.price if self.ticket and self.ticket.event else None)

    @transaction.atomic
    def successful_request(self):
        if not self.ticket:
            return
        EventTicket.objects.filter(models.Q(pk=self.ticket_id) | models.Q(group_leader_id=self.ticket_id), status=EventTicket.Status.PENDING).update(status=EventTicket.Status.ACTIVE)
        self.is_accepted = True
        self.save(update_fields=["is_accepted"])

    @transaction.atomic
    def unsuccessful_request(self):
        if not self.ticket:
            return
        if self.is_accepted:
            return
        EventTicket.objects.filter(models.Q(pk=self.ticket_id) | models.Q(group_leader_id=self.ticket_id), status=EventTicket.Status.PENDING).update(status=EventTicket.Status.CANCELLED)
        self.is_accepted = False
        self.save(update_fields=["is_accepted"])
