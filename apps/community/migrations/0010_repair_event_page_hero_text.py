from django.db import migrations


def repair_question_mark_text(apps, schema_editor):
    EventPageHero = apps.get_model("community", "EventPageHero")
    EventPageHero.objects.using(schema_editor.connection.alias).filter(
        title__contains="?"
    ).update(
        title="هم‌نوا شوید؛ در لحظه‌هایی که کنار هم می‌سازیم",
        description=(
            "در همایش‌ها و رویدادهای طریق شکرگزاری شرکت کنید. برای رویدادهای "
            "رایگان ثبت‌نام کنید و برای رویدادهای پولی بلیت خریداری نمایید."
        ),
    )


class Migration(migrations.Migration):
    dependencies = [("community", "0009_seed_event_page_hero")]

    operations = [
        migrations.RunPython(repair_question_mark_text, migrations.RunPython.noop),
    ]
