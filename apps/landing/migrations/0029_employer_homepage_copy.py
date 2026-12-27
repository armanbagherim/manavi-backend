# -*- coding: utf-8 -*-
from django.db import migrations

HERO_TITLE = "هم‌مسیر شویم، تا جهانی زیباتر بسازیم"
OLD_URL = "/courses/5/دوره-۱۲-قدم-شکرگزاری"
NEW_DESCRIPTION = (
    "گاهی یک دیدار، یک گفت‌وگو، یک تجربه مشترک، آغاز فصلی بزرگ در زندگی است. "
    "بیش از پنج سال است که هر صبح و عصر، بی‌وقفه، با برنامه‌های آنلاین و رایگان "
    "در کنار شماییم؛ تا در هم‌افزایی با یکدیگر، مسیر آگاهی، رشد و شکوفایی را تجربه کنیم."
)


def update_first_employer_slide(apps, schema_editor):
    alias = schema_editor.connection.alias
    SliderItem = apps.get_model("landing", "SliderItem")
    candidates = SliderItem.objects.using(alias).filter(
        slider__is_active=True,
        is_active=True,
        sort_order=1,
        title=HERO_TITLE,
        primary_button_text="مشاهده دوره",
        primary_button_url=OLD_URL,
    )

    # Guard the edit tightly. If the expected original is absent or ambiguous,
    # leave the administrator's existing content untouched.
    if candidates.count() != 1:
        return

    candidates.update(
        title=HERO_TITLE,
        description=NEW_DESCRIPTION,
        primary_button_text="همه دوره‌ها",
        primary_button_url="/courses",
    )


def create_candidate_v4(apps, schema_editor):
    alias = schema_editor.connection.alias
    Release = apps.get_model("landing", "AppRelease")
    Release.objects.using(alias).get_or_create(
        version_code=4,
        defaults={
            "version_name": "1.0.0",
            "changelog": [
                "دسترسی بومی به دوره‌ها، رادیو، جلسات، رویدادها و دیوار شکرگزاری",
                "پخش و ادامه از آخرین موقعیت، مدیریت دانلود جلسات و پیگیری خرید کتاب",
                "اطلاع‌رسانی نسخه و مشاهده تاریخچه تغییرات",
                "دسته‌بندی روشن گفتگوهای روزانه، دوره‌های کاربردی و دوره‌های پایه شناختی",
                "نمایش دوره شکرگزاری و قدرت ایمان در بخش آموزه‌های مرتبط با همایش، بدون ساخت رویداد یا ثبت‌نام جعلی",
                "اصلاح عنوان، متن و دکمه اصلی بنر صفحه نخست برای دسترسی به همه دوره‌ها",
                "بهبود معرفی بخش‌های اصلی و مسیر دسترسی به محتوای سایت و اپ",
            ],
            "mandatory": False,
            "published": False,
            "released_at": None,
            "bazaar_url": "",
            "myket_url": "",
            "direct_url": "",
        },
    )


class Migration(migrations.Migration):
    dependencies = [
        ("landing", "0028_app_release"),
    ]

    operations = [
        migrations.RunPython(update_first_employer_slide, migrations.RunPython.noop),
        migrations.RunPython(create_candidate_v4, migrations.RunPython.noop),
    ]
