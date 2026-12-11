from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.community.models import (
    Event,
    GratitudePost,
    OnlineSession,
    SessionRegistration,
)

User = get_user_model()


class Command(BaseCommand):
    help = "Seed test data for community app (sessions, events, gratitude posts)"

    def handle(self, *args, **options):
        # --- Online Sessions ---
        sessions_data = [
            {
                "title": "جلسه صبحگاهی شکرگزاری",
                "session_type": "morning",
                "description": "جلسه صبحگاهی طریق شکرگزاری با تمرکز بر شروع روز با انرژی مثبت و قدردانی.",
                "schedule_day": 0,  # Saturday
                "schedule_time": "07:30:00",
                "capacity": 100,
                "meeting_url": "https://meet.google.com/abc-morning",
            },
            {
                "title": "جلسه عصرگاهی شکرگزاری",
                "session_type": "evening",
                "description": "جلسه عصرگاهی با مرور روز و تمرین شکرگزاری قبل از خواب.",
                "schedule_day": 0,
                "schedule_time": "19:00:00",
                "capacity": 150,
                "meeting_url": "https://meet.google.com/abc-evening",
            },
            {
                "title": "جلسه صبحگاهی (سه‌شنبه)",
                "session_type": "morning",
                "description": "جلسه صبحگاهی ویژه روزهای میانی هفته.",
                "schedule_day": 2,  # Tuesday
                "schedule_time": "08:00:00",
                "capacity": 80,
                "meeting_url": "https://meet.google.com/abc-tuesday",
            },
            {
                "title": "کارگاه آنلاین شکرگزاری",
                "session_type": "other",
                "description": "کارگاه تخصصی آشنایی با تکنیک‌های شکرگزاری در زندگی روزمره.",
                "schedule_day": 4,  # Thursday
                "schedule_time": "17:00:00",
                "capacity": 50,
                "meeting_url": "https://meet.google.com/abc-workshop",
            },
        ]

        sessions = []
        for data in sessions_data:
            session, created = OnlineSession.objects.get_or_create(
                title=data["title"], defaults=data
            )
            sessions.append(session)
            self.stdout.write(
                f"{'Created' if created else 'Exists'} session: {session.title}"
            )

        # --- Events ---
        now = timezone.now()
        events_data = [
            {
                "title": "همایش سالانه شکرگزاری",
                "description": "همایش سالانه همراهان طریق شکرگزاری با حضور علیرضا عبدی و جمعی از همراهان.\n\nموضوعات:\n- مروری بر دستاوردهای سال\n- کارگاه‌های عملی شکرگزاری\n- جلسه پرسش و پاسخ",
                "event_type": "hybrid",
                "event_date": now + timedelta(days=14),
                "end_date": now + timedelta(days=14, hours=4),
                "online_url": "https://meet.google.com/conference-live",
                "address": "تهران، سالن همایش",
                "capacity": 200,
                "price": 0,
            },
            {
                "title": "وبینار رایگان: شکرگزاری در بحران",
                "description": "وبینار آنلاین رایگان درباره نقش شکرگزاری در عبور از بحران‌ها و سختی‌های زندگی.",
                "event_type": "online",
                "event_date": now + timedelta(days=7),
                "end_date": now + timedelta(days=7, hours=2),
                "online_url": "https://meet.google.com/webinar-free",
                "capacity": 500,
                "price": 0,
            },
            {
                "title": "کارگاه حضوری شکرگزاری",
                "description": "کارگاه حضوری و تعاملی با تمرکز بر تکنیک‌های عملی شکرگزاری. ظرفیت محدود.",
                "event_type": "in_person",
                "event_date": now + timedelta(days=21),
                "end_date": now + timedelta(days=21, hours=3),
                "address": "اصفهان، مرکز فرهنگی",
                "capacity": 30,
                "price": 500000,
            },
            {
                "title": "دوره آنلاین پیشرفته شکرگزاری",
                "description": "دوره آنلاین ۴ جلسه‌ای با محتوای تخصصی‌تر برای همراهان باتجربه.",
                "event_type": "online",
                "event_date": now + timedelta(days=30),
                "end_date": now + timedelta(days=30, hours=8),
                "online_url": "https://meet.google.com/course-advanced",
                "capacity": 100,
                "price": 1000000,
            },
        ]

        for data in events_data:
            event, created = Event.objects.get_or_create(
                title=data["title"], defaults=data
            )
            self.stdout.write(f"{'Created' if created else 'Exists'} event: {event.title}")

        # --- Gratitude Posts (approved) ---
        user = User.objects.filter(is_active=True).first()
        posts_data = [
            {
                "text": "سه ماهه که هر صبح قبل از شروع کار شکرگزاری می‌کنم. واقعاً زندگی‌ام متحول شده. حس سبکی و آرامش عجیبی دارم. ممنون از این مسیر.",
            },
            {
                "text": "تجربه من از شرکت در جلسات عصرگاهی: قبلاً همیشه استرس داشتم ولی الان یاد گرفتم لحظه رو زندگی کنم. شکرگزاری واقعاً جواب می‌ده.",
            },
            {
                "text": "بعد از شروع شکرگزاری، رابطه‌ام با خانواده بهتر شده. صبرم بیشتر شده و دعواها کمتر. این مسیر واقعاً معجزه می‌کنه.",
            },
            {
                "text": "اولش فکر می‌کردم شکرگزاری یه مد روزه ولی الان بعد از ۶ ماه می‌فهمم چقدر عمیق و کاربردیه. به همه پیشنهاد می‌کنم امتحان کنن.",
            },
        ]

        for i, data in enumerate(posts_data):
            post, created = GratitudePost.objects.get_or_create(
                text=data["text"],
                defaults={
                    "user": user,
                    "is_approved": True,
                    "is_active": True,
                },
            )
            self.stdout.write(f"{'Created' if created else 'Exists'} gratitude post #{i+1}")

        # --- Sample registrations for first session ---
        if sessions and user:
            for s in sessions[:2]:
                _, created = SessionRegistration.objects.get_or_create(
                    session=s, user=user, defaults={"status": "active"}
                )
                if created:
                    self.stdout.write(f"Registered user in session: {s.title}")

        self.stdout.write(self.style.SUCCESS("Seed data created successfully!"))
