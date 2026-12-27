from rest_framework import serializers
from apps.base.public_names import public_name, public_user_name

try:
    from mutagen import File as MutagenFile
except ImportError:
    MutagenFile = None

from .models import (
    Donation,
    DonationCampaign,
    Event,
    EventPageHero,
    EventTicket,
    GratitudePost,
    GratitudeReply,
    OnlineSession,
    SessionRegistration,
)

MAX_AUDIO_SIZE = 10 * 1024 * 1024
MAX_AUDIO_DURATION = 120


def _display_name(user):
    if not user:
        return "کاربر"
    full_name = " ".join(
        part for part in (user.first_name, user.last_name) if part
    ).strip()
    return full_name or user.username or "کاربر"


class OnlineSessionSerializer(serializers.ModelSerializer):
    registered_count = serializers.IntegerField(read_only=True)
    is_full = serializers.BooleanField(read_only=True)
    is_registered = serializers.SerializerMethodField()
    my_registration_status = serializers.SerializerMethodField()

    class Meta:
        model = OnlineSession
        fields = [
            "id",
            "title",
            "session_type",
            "description",
            "meeting_url",
            "schedule_day",
            "schedule_time",
            "capacity",
            "start_date",
            "end_date",
            "is_active",
            "registered_count",
            "is_full",
            "is_registered",
            "my_registration_status",
            "created_at",
        ]

    def get_is_registered(self, obj):
        request = self.context.get("request")
        if not request or not request.user or not request.user.is_authenticated:
            return False
        return obj.registrations.filter(
            user=request.user, status=SessionRegistration.Status.ACTIVE
        ).exists()

    def get_my_registration_status(self, obj):
        request = self.context.get("request")
        if not request or not request.user or not request.user.is_authenticated:
            return None
        reg = obj.registrations.filter(user=request.user).first()
        return reg.status if reg else None


class SessionRegistrationSerializer(serializers.ModelSerializer):
    session_title = serializers.CharField(source="session.title", read_only=True)
    session_type = serializers.CharField(source="session.session_type", read_only=True)
    schedule_day = serializers.IntegerField(source="session.schedule_day", read_only=True)
    schedule_time = serializers.TimeField(source="session.schedule_time", read_only=True)

    class Meta:
        model = SessionRegistration
        fields = [
            "id",
            "session",
            "session_title",
            "session_type",
            "schedule_day",
            "schedule_time",
            "status",
            "created_at",
        ]


class GratitudePostSerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()
    display_name = serializers.SerializerMethodField()
    audio_url = serializers.SerializerMethodField()
    likes_count = serializers.IntegerField(read_only=True)
    dislikes_count = serializers.IntegerField(read_only=True)
    reposts_count = serializers.IntegerField(read_only=True)
    replies_count = serializers.IntegerField(read_only=True)
    my_reaction = serializers.SerializerMethodField()

    class Meta:
        model = GratitudePost
        fields = [
            "id",
            "user_name",
            "text",
            "audio",
            "audio_url",
            "is_anonymous",
            "display_name",
            "category",
            "likes_count",
            "dislikes_count",
            "reposts_count",
            "replies_count",
            "my_reaction",
            "is_approved",
            "created_at",
        ]
        read_only_fields = fields

    def get_user_name(self, obj):
        if obj.is_anonymous:
            return public_name(obj.display_name, "کاربر ناشناس")
        return public_user_name(obj.user)

    def get_display_name(self, obj):
        # Existing clients may read the raw alias directly. Protect both fields.
        return public_name(obj.display_name, "") if obj.is_anonymous else ""

    def get_audio_url(self, obj):
        if obj.audio:
            request = self.context.get("request")
            url = obj.audio.url
            return request.build_absolute_uri(url) if request else url
        return None

    def get_my_reaction(self, obj):
        request = self.context.get("request")
        if not request or not request.user or not request.user.is_authenticated:
            return None
        reaction = obj.reactions.filter(user=request.user).first()
        return reaction.reaction if reaction else None


class GratitudePostCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = GratitudePost
        fields = ["text", "audio", "is_anonymous", "display_name", "category"]

    def validate(self, attrs):
        if not attrs.get("text") and not attrs.get("audio"):
            raise serializers.ValidationError("متن یا فایل صوتی باید ارسال شود.")
        return attrs

    def validate_display_name(self, value):
        return public_name(value, "")

    def validate_audio(self, value):
        if not value:
            return value
        if value.size > MAX_AUDIO_SIZE:
            raise serializers.ValidationError("حجم فایل صوتی باید حداکثر ۱۰ مگابایت باشد.")
        if MutagenFile is not None:
            duration = None
            try:
                value.seek(0)
                info = MutagenFile(value)
                duration = info.info.length if info is not None else None
            except Exception:
                duration = None
            finally:
                value.seek(0)
            if duration and duration > MAX_AUDIO_DURATION:
                raise serializers.ValidationError("مدت فایل صوتی باید حداکثر ۱۲۰ ثانیه باشد.")
        return value


class GratitudeReplySerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()

    class Meta:
        model = GratitudeReply
        fields = ["id", "user_name", "content", "is_approved", "created_at"]
        read_only_fields = ["id", "user_name", "is_approved", "created_at"]

    def get_user_name(self, obj):
        return public_user_name(obj.user)


class GratitudeReactSerializer(serializers.Serializer):
    reaction = serializers.ChoiceField(choices=["like", "dislike", "none"])


class DonationSerializer(serializers.ModelSerializer):
    transaction_reference = serializers.CharField(
        source="transaction.reference_id", read_only=True, default=None
    )
    campaign = serializers.PrimaryKeyRelatedField(read_only=True)
    campaign_name = serializers.CharField(source="campaign.name", read_only=True, default=None)

    class Meta:
        model = Donation
        fields = [
            "id",
            "amount",
            "note",
            "status",
            "campaign",
            "campaign_name",
            "transaction_reference",
            "created_at",
        ]
        read_only_fields = fields


class DonationCreateSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=12, decimal_places=0, min_value=1000)
    note = serializers.CharField(max_length=500, required=False, allow_blank=True)
    campaign = serializers.PrimaryKeyRelatedField(
        queryset=DonationCampaign.objects.filter(is_active=True), required=False, allow_null=True
    )


class DonationCampaignSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    raised_amount = serializers.SerializerMethodField()
    progress_percent = serializers.SerializerMethodField()

    class Meta:
        model = DonationCampaign
        fields = [
            "id",
            "name",
            "description",
            "target_amount",
            "raised_amount",
            "progress_percent",
            "image",
            "image_url",
            "is_active",
            "created_at",
        ]
        read_only_fields = fields

    def get_image_url(self, obj):
        if obj.image:
            request = self.context.get("request")
            url = obj.image.url
            return request.build_absolute_uri(url) if request else url
        return None

    def get_raised_amount(self, obj):
        return obj.raised_amount if obj.target_amount and obj.target_amount > 0 else None

    def get_progress_percent(self, obj):
        return obj.progress_percent


class EventSerializer(serializers.ModelSerializer):
    registered_count = serializers.IntegerField(read_only=True)
    is_full = serializers.BooleanField(read_only=True)
    is_free = serializers.BooleanField(read_only=True)
    seats_enabled = serializers.SerializerMethodField()
    total_seats = serializers.SerializerMethodField()
    available_seats = serializers.IntegerField(read_only=True, allow_null=True)
    my_ticket_status = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            "id",
            "title",
            "description",
            "image",
            "image_url",
            "event_type",
            "event_date",
            "end_date",
            "online_url",
            "address",
            "capacity",
            "seats_enabled",
            "total_seats",
            "available_seats",
            "price",
            "is_active",
            "registered_count",
            "is_full",
            "is_free",
            "my_ticket_status",
            "created_at",
        ]

    def get_image_url(self, obj):
        if obj.image:
            request = self.context.get("request")
            url = obj.image.url
            return request.build_absolute_uri(url) if request else url
        return None

    def get_seats_enabled(self, obj):
        return obj.effective_seats_enabled

    def get_total_seats(self, obj):
        return obj.effective_total_seats

    def get_my_ticket_status(self, obj):
        request = self.context.get("request")
        if not request or not request.user or not request.user.is_authenticated:
            return None
        ticket = obj.tickets.filter(user=request.user, status=EventTicket.Status.ACTIVE).first() or obj.tickets.filter(user=request.user, status=EventTicket.Status.PENDING).first()
        return ticket.status if ticket else None


class EventPageHeroSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = EventPageHero
        fields = ["id", "title", "description", "image", "image_url", "is_visible"]
        read_only_fields = fields

    def get_image_url(self, obj):
        if obj.image:
            request = self.context.get("request")
            url = obj.image.url
            return request.build_absolute_uri(url) if request else url
        return None


class EventTicketSerializer(serializers.ModelSerializer):
    event_title = serializers.CharField(source="event.title", read_only=True)
    event_date = serializers.DateTimeField(source="event.event_date", read_only=True)
    event_price = serializers.DecimalField(
        source="event.price", max_digits=12, decimal_places=0, read_only=True
    )
    transaction_reference = serializers.CharField(
        source="transaction.reference_id", read_only=True, default=None
    )
    qr_image = serializers.SerializerMethodField()
    is_checked_in = serializers.BooleanField(read_only=True)

    class Meta:
        model = EventTicket
        fields = [
            "id",
            "event",
            "event_title",
            "event_date",
            "event_price",
            "status",
            "transaction_reference",
            "ticket_code",
            "qr_image",
            "seat_number",
            "checked_in_at",
            "is_checked_in",
            "created_at",
        ]

    def to_representation(self, instance):
        if isinstance(instance, EventTicket):
            instance.ensure_ticket_identity()
        return super().to_representation(instance)

    def get_qr_image(self, obj):
        if obj.qr_image:
            request = self.context.get("request")
            url = obj.qr_image.url
            return request.build_absolute_uri(url) if request else url
        return None


class EventAttendeeSerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()
    phone_number = serializers.CharField(source="user.phone_number", read_only=True, default=None)
    email = serializers.EmailField(source="user.email", read_only=True, default=None)
    is_checked_in = serializers.BooleanField(read_only=True)

    class Meta:
        model = EventTicket
        fields = [
            "id",
            "user_name",
            "phone_number",
            "email",
            "seat_number",
            "ticket_code",
            "status",
            "checked_in_at",
            "is_checked_in",
            "created_at",
        ]

    def get_user_name(self, obj):
        return _display_name(obj.user)


class EventRegisterSerializer(serializers.Serializer):
    seat_number = serializers.CharField(max_length=50, required=False, allow_blank=True)
    seat_numbers = serializers.ListField(child=serializers.IntegerField(min_value=1), required=False, allow_empty=False, max_length=20)


class CheckInSerializer(serializers.Serializer):
    ticket_code = serializers.CharField(max_length=64, trim_whitespace=True)
