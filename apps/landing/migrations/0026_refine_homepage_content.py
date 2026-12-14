from importlib import import_module

from django.db import migrations


INTRO_SUMMARY = "علیرضا عبدی، بنیان‌گذار و مدرس «طریق شکرگزاری»، مسیر جست‌وجوی معنای زندگی را با کشف نیروی شکرگزاری پیوند زد. او امروز با تألیف کتاب، تولید محتوای صوتی و برگزاری دوره‌ها، تجربه‌های خود را در زمینهٔ خودشناسی، خداشناسی و بهبود روابط به اشتراک می‌گذارد."


def refine_content(apps, schema_editor):
    alias = schema_editor.connection.alias
    Landing = apps.get_model("landing", "Landing")
    AboutUs = apps.get_model("landing", "AboutUs")
    Banner = apps.get_model("base", "Banner")
    Course = apps.get_model("courses", "Course")
    Category = apps.get_model("courses", "Category")
    previous_intro = import_module("apps.landing.migrations.0023_landing_introduction_text").INTRODUCTION
    Landing.objects.using(alias).filter(introduction_text=previous_intro).update(introduction_text=INTRO_SUMMARY)

    video = Banner.objects.using(alias).filter(video__endswith="/abdi.mp4").first()
    if video:
        AboutUs.objects.using(alias).filter(
            about_video="landing/about-us/videos/about_video_placeholder.svg"
        ).update(about_video=str(video.video))

    course_category = Category.objects.using(alias).filter(slug="دوره-های-آموزشی-ویژه-1366").first()
    school = Course.objects.using(alias).filter(title="دوره مدرسه معنوی").first()
    if school and course_category:
        if school.category_id and Category.objects.using(alias).filter(
            pk=school.category_id, slug="گفت-و-گو-های-آنلاین"
        ).exists():
            school.category_id = course_category.pk
            school.save(using=alias, update_fields=["category"])
        for landing in Landing.objects.using(alias).all():
            landing.discussions.remove(school)
            landing.special_courses.add(school)

    schedules = {
        "گفت و گوهای صبحگاهی": "هر روز، از ساعت ۵:۳۰ تا ۷:۳۰ صبح",
        "گفت و گوهای عصرگاهی": "هر روز، از ساعت ۱۹ تا ۲۱",
        "دوره مدرسه معنوی": "هر روز، از ساعت ۱۷:۳۰ تا ۱۸:۳۰",
    }
    for title, schedule in schedules.items():
        for course in Course.objects.using(alias).filter(title=title):
            if not course.schedule_text:
                course.schedule_text = schedule
                course.save(using=alias, update_fields=["schedule_text"])


class Migration(migrations.Migration):
    dependencies = [
        ("landing", "0025_landing_prayer_audio"),
        ("courses", "0025_course_goals_course_schedule_text_course_syllabus_and_more"),
    ]
    operations = [migrations.RunPython(refine_content, migrations.RunPython.noop)]
