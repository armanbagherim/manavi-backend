"""Curated homepage groups shared by the website and mobile app.

This is editorial placement only. It must not alter course categories, delivery
type, price, enrollment, or access rules. Item IDs are the production catalog
IDs confirmed from the public course list; missing/inactive rows are omitted.
"""

from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.courses.models import Course
from apps.courses.serializers import CourseListSerializer

HOMEPAGE_SECTIONS = (
    {
        "key": "daily_conversations",
        "title": "گفتگوهای روزانه آنلاین",
        "order": 1,
        "items": (
            (3, "کارگاههای-شکرگزاری"),
            (1, "گفت-و-گوهای-صبحگاهی-577"),
            (2, "گفت-و-گوهای-عصرگاهی"),
            (12, "دوره-مدرسه-معنوی-912411"),
        ),
    },
    {
        "key": "practical_courses",
        "title": "دوره‌های آموزشی کاربردی",
        "order": 2,
        "items": (
            (5, "دوره-۱۲-قدم-شکرگزاری"),
            (13, "دوره-برنامه-ریزی-و-هدف-گذاری"),
        ),
    },
    {
        "key": "foundational_offline",
        "title": "دوره‌های پایه شناختی (آفلاین)",
        "order": 3,
        "items": (
            (4, "صفات-الهی"),
            (16, "مباحث-متنوع-627"),
            (8, "اختیار-و-اجبار"),
            (10, "خودپرستی-و-دگرپرستی"),
        ),
    },
    {
        "key": "events_courses",
        "title": "دوره‌های مرتبط با همایش‌ها",
        "order": 4,
        "items": ((15, "دوره-شکرگزاری-و-قدرت-ایمان-84442"),),
    },
)


class HomepageSectionsAPIView(APIView):
    """Return the same curated course groups to web and native clients.

    ``items`` use the canonical course-list representation so clients continue
    to receive server-authoritative price, access, image, and slug data.
    """

    permission_classes = [AllowAny]

    def get(self, request, *args, **kwargs):
        sections = []
        for definition in HOMEPAGE_SECTIONS:
            refs = definition["items"]
            ids = [pk for pk, _slug in refs]
            courses_by_id = {
                course.id: course
                for course in Course.objects.filter(
                    id__in=ids,
                    slug__in=[slug for _pk, slug in refs],
                    is_active=True,
                )
                .select_related("category", "author")
                .prefetch_related("discounts", "chapters__episodes")
            }
            ordered_courses = [
                courses_by_id[pk]
                for pk, expected_slug in refs
                if pk in courses_by_id and courses_by_id[pk].slug == expected_slug
            ]
            sections.append(
                {
                    "key": definition["key"],
                    "title": definition["title"],
                    "order": definition["order"],
                    "courses": CourseListSerializer(
                        ordered_courses, many=True, context={"request": request}
                    ).data,
                }
            )

        return Response({"version": 1, "sections": sections})
