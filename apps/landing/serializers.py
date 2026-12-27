from rest_framework import serializers
from django.utils import timezone

from apps.base.models import UserReview
from apps.base.public_names import public_name, public_user_name
from apps.base.serializers import BannerSerializer, FAQSerializer, UserReviewSerializer
from apps.courses.serializers import CourseListSerializer
from apps.shop.serializers import ProductListSerializer

from .models import (
    AboutUs,
    Landing,
    LandingStatistics,
    RadioStation,
    RadioTrack,
    Slider,
    SliderItem,
    UserReviewPage,
)


class LandingStatisticsSerializer(serializers.ModelSerializer):
    class Meta:
        model = LandingStatistics
        fields = ["id", "title", "value"]
        read_only_fields = ["id"]


class SliderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = SliderItem
        fields = [
            "id",
            "slider",
            "title",
            "description",
            "image",
            "primary_button_text",
            "primary_button_url",
            "secondary_button_text",
            "secondary_button_url",
            "background_color",
            "sort_order",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
        extra_kwargs = {
            "sort_order": {"required": False, "allow_null": True},
            "description": {"required": False, "allow_blank": True},
            "primary_button_text": {"required": False, "allow_blank": True},
            "primary_button_url": {"required": False, "allow_blank": True},
            "secondary_button_text": {"required": False, "allow_blank": True},
            "secondary_button_url": {"required": False, "allow_blank": True},
            "background_color": {"required": False, "allow_blank": True},
        }

    def validate(self, attrs):
        instance = self.instance

        def get_value(field_name):
            if field_name in attrs:
                return attrs[field_name]
            if instance is not None:
                return getattr(instance, field_name)
            return None

        button_pairs = [
            ("primary_button_text", "primary_button_url"),
            ("secondary_button_text", "secondary_button_url"),
        ]
        for text_field, url_field in button_pairs:
            text = get_value(text_field)
            url = get_value(url_field)
            if bool(text) != bool(url):
                raise serializers.ValidationError(
                    {url_field: "Button text and button URL must be provided together."}
                )
        return attrs


class SliderSerializer(serializers.ModelSerializer):
    items = SliderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Slider
        fields = [
            "id",
            "name",
            "is_active",
            "auto_play",
            "auto_play_interval",
            "items",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class EmptyOnUnsavedModelMixin:
    """Return a safe default representation for unsaved model instances.

    This avoids touching many-to-many relations (which require a primary key)
    and ensures a stable response shape with nulls/empty arrays.
    """

    def to_representation(self, instance):
        # If instance has no primary key, build a default representation without
        # accessing related managers that would raise on unsaved instances.
        if getattr(instance, "pk", None) is None:
            data = {}
            for field in self._readable_fields:
                field_name = field.field_name
                data[field_name] = [] if getattr(field, "many", False) else None
            return data
        return super().to_representation(instance)


class LandingSerializer(EmptyOnUnsavedModelMixin, serializers.ModelSerializer):
    announcement = serializers.SerializerMethodField()
    statistics = LandingStatisticsSerializer(many=True, read_only=True)
    reviews = UserReviewSerializer(many=True, read_only=True)
    faqs = FAQSerializer(many=True, read_only=True)
    products = ProductListSerializer(many=True, read_only=True)
    discussions = CourseListSerializer(many=True, read_only=True)
    podcasts = CourseListSerializer(many=True, read_only=True)
    special_courses = CourseListSerializer(many=True, read_only=True)
    seminars = BannerSerializer(many=True, read_only=True)
    seminar_banners = BannerSerializer(many=True, read_only=True)
    we_are_with_you_banners = BannerSerializer(many=True, read_only=True)

    def get_announcement(self, obj):
        now = timezone.now()
        if (not obj.announcement_is_active or not obj.announcement_message or
                obj.announcement_starts_at and obj.announcement_starts_at > now or
                obj.announcement_ends_at and obj.announcement_ends_at <= now):
            return None
        return {
            "message": obj.announcement_message,
            "link_label": obj.announcement_link_label,
            "link_url": obj.announcement_link_url,
        }

    class Meta:
        model = Landing
        fields = [
            "id",
            "banner",
            "banner_mobile",
            "hero_image",
            "hero_image_mobile",
            "hero_heading",
            "hero_subtitle",
            "hero_description",
            "hero_primary_label",
            "hero_primary_url",
            "hero_secondary_label",
            "hero_secondary_url",
            "hero_is_visible",
            "hero_audio",
            "support_heading",
            "support_description",
            "support_audio",
            "support_is_visible",
            "introduction_text",
            "announcement",
            "statistics",
            "reviews",
            "faqs",
            "products",
            "discussions",
            "podcasts",
            "special_courses",
            "seminars",
            "seminar_banners",
            "we_are_with_you_banners",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class AboutUsSerializer(EmptyOnUnsavedModelMixin, serializers.ModelSerializer):
    our_goals = BannerSerializer(many=True, read_only=True)

    class Meta:
        model = AboutUs
        fields = [
            "id",
            "hero_image",
            "hero_image_mobile",
            "spiritual_goals_image",
            "journey_start_summary",
            "about",
            "about_video",
            "our_mission",
            "our_goals",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


def media_url(value, context):
    if not value:
        return None
    url = value.url
    request = context.get("request")
    return request.build_absolute_uri(url) if request else url


class UserReviewPublicSerializer(serializers.ModelSerializer):
    status = serializers.SerializerMethodField()
    alias = serializers.SerializerMethodField()
    image = serializers.SerializerMethodField()
    video = serializers.SerializerMethodField()
    voice = serializers.SerializerMethodField()
    author_name = serializers.SerializerMethodField()
    course = serializers.SerializerMethodField()
    course_title = serializers.SerializerMethodField()
    learning_path = serializers.SerializerMethodField()
    learning_path_title = serializers.SerializerMethodField()

    class Meta:
        model = UserReview
        fields = [
            "id",
            "title",
            "description",
            "image",
            "video",
            "voice",
            "status",
            "alias",
            "author_name",
            "course",
            "course_title",
            "learning_path",
            "learning_path_title",
            "created_at",
        ]
        read_only_fields = fields

    def get_status(self, obj):
        return getattr(obj, "status", None)

    def get_alias(self, obj):
        return public_name(getattr(obj, "alias", None), "") or None

    def get_image(self, obj):
        return media_url(getattr(obj, "image", None), self.context)

    def get_video(self, obj):
        return media_url(obj.video, self.context)

    def get_voice(self, obj):
        return media_url(obj.voice, self.context)

    def get_author_name(self, obj):
        alias = public_name(getattr(obj, "alias", None), "")
        return alias or public_user_name(obj.uploaded_by)

    def get_course(self, obj):
        course = getattr(obj, "course", None)
        return getattr(course, "pk", None) if course else None

    def get_course_title(self, obj):
        course = getattr(obj, "course", None)
        if not course:
            return None
        return getattr(course, "title", None) or (
            course if isinstance(course, str) else None
        )

    def get_learning_path(self, obj):
        learning_path = getattr(obj, "learning_path", None)
        return getattr(learning_path, "pk", None) if learning_path else None

    def get_learning_path_title(self, obj):
        learning_path = getattr(obj, "learning_path", None)
        if not learning_path:
            return None
        return (
            getattr(learning_path, "name", None)
            or getattr(learning_path, "title", None)
            or (learning_path if isinstance(learning_path, str) else None)
        )


class UserReviewSubmitSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)
    alias = serializers.CharField(max_length=255, required=False, allow_blank=True)
    image = serializers.ImageField(required=False, allow_null=True)
    video = serializers.FileField(required=False, allow_null=True)
    voice = serializers.FileField(required=False, allow_null=True)
    course = serializers.IntegerField(required=False, allow_null=True)
    learning_path = serializers.IntegerField(required=False, allow_null=True)

    def validate_alias(self, value):
        return public_name(value, "")

    def validate(self, attrs):
        has_text = bool((attrs.get("description") or "").strip())
        has_media = any(attrs.get(name) for name in ("image", "video", "voice"))
        if not has_text and not has_media:
            raise serializers.ValidationError(
                _("متن، تصویر، ویدیو یا صوت باید ارسال شود.")
            )
        return attrs

    def create(self, validated_data):
        data = dict(validated_data)
        for field_name in ("course", "learning_path"):
            value = data.pop(field_name, None)
            if value is not None:
                data[f"{field_name}_id"] = value
        data["status"] = "pending"
        return UserReview.objects.create(
            uploaded_by=self.context["request"].user, **data
        )


class UserReviewPageSerializer(EmptyOnUnsavedModelMixin, serializers.ModelSerializer):
    reviews = serializers.SerializerMethodField()

    class Meta:
        model = UserReviewPage
        fields = [
            "hero_image",
            "hero_image_mobile",
            "reviews",
        ]

    def get_reviews(self, obj):
        queryset = UserReview.objects.filter(status="approved")
        return UserReviewPublicSerializer(
            queryset, many=True, context=self.context
        ).data


class RadioStationSerializer(serializers.ModelSerializer):
    cover = serializers.SerializerMethodField()

    class Meta:
        model = RadioStation
        fields = ["title", "description", "stream_url", "cover"]
        read_only_fields = fields

    def get_cover(self, obj):
        return media_url(obj.cover, self.context)


class RadioTrackSerializer(serializers.ModelSerializer):
    audio_url = serializers.SerializerMethodField()

    class Meta:
        model = RadioTrack
        fields = ["id", "title", "audio_url", "created_at"]
        read_only_fields = fields

    def get_audio_url(self, obj):
        return media_url(obj.audio, self.context)


class RadioPostAudioSerializer(serializers.ModelSerializer):
    audio_url = serializers.SerializerMethodField()

    class Meta:
        from .models import RadioPostAudio
        model = RadioPostAudio
        fields = ["id", "title", "audio_url"]

    def get_audio_url(self, obj):
        return media_url(obj.audio, self.context)


class RadioPostSerializer(serializers.ModelSerializer):
    audios = RadioPostAudioSerializer(many=True, read_only=True)
    cover = serializers.SerializerMethodField()
    summary = serializers.SerializerMethodField()

    class Meta:
        from .models import RadioPost
        model = RadioPost
        fields = ["id", "title", "summary", "content", "cover", "created_at", "audios"]

    def get_cover(self, obj):
        return media_url(obj.cover, self.context)

    def get_summary(self, obj):
        from django.utils.html import strip_tags
        return (obj.summary or strip_tags(obj.content))[:250]
