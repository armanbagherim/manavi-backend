from django.db import migrations


def create_default_hero(apps, schema_editor):
    EventPageHero = apps.get_model("community", "EventPageHero")
    if not EventPageHero.objects.exists():
        EventPageHero.objects.create(
            title="هم‌نوا شوید؛ در لحظه‌هایی که کنار هم می‌سازیم",
            description=(
                "در همایش‌ها و رویدادهای طریق شکرگزاری شرکت کنید. برای رویدادهای "
                "رایگان ثبت‌نام کنید و برای رویدادهای پولی بلیت خریداری نمایید."
            ),
        )


class Migration(migrations.Migration):
    dependencies = [("community", "0008_eventpagehero")]

    operations = [
        migrations.RunPython(create_default_hero, migrations.RunPython.noop),
    ]
