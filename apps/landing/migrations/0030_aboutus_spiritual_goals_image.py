# Generated as a nullable content field; no image is seeded or fabricated.
from pathlib import Path

from django.core.files import File
from django.core.files.storage import FileSystemStorage, default_storage
from django.db import migrations, models


def seed_verified_portrait_on_local_storage(apps, schema_editor):
    """Attach the checked-in genuine portrait only on safe local file storage.

    Remote storage is intentionally left untouched for an admin upload/explicit
    rollout; no network write is made as a side effect of a database migration.
    Existing file names and non-empty AboutUs fields are never overwritten.
    """
    storage = default_storage
    if not isinstance(storage, FileSystemStorage):
        return

    alias = schema_editor.connection.alias
    database_name = str(schema_editor.connection.settings_dict.get("NAME", ""))
    if schema_editor.connection.vendor == "sqlite" and "mode=memory" in database_name:
        return

    AboutUs = apps.get_model("landing", "AboutUs")
    source = Path(__file__).resolve().parent.parent / "seed_assets" / "about_us" / "abdi-spiritual-goals.jpg"
    target = "landing/about-us/spiritual-goals/abdi-spiritual-goals.jpg"
    if not source.is_file() or storage.exists(target):
        return

    empty_records = AboutUs.objects.using(alias).filter(
        spiritual_goals_image__isnull=True
    ) | AboutUs.objects.using(alias).filter(spiritual_goals_image="")
    if not empty_records.exists():
        return

    with source.open("rb") as image_file:
        stored_name = storage.save(target, File(image_file))
    for record in empty_records.iterator():
        record.spiritual_goals_image = stored_name
        record.save(using=alias, update_fields=["spiritual_goals_image"])


class Migration(migrations.Migration):
    dependencies = [
        ("landing", "0029_employer_homepage_copy"),
    ]

    operations = [
        migrations.AddField(
            model_name="aboutus",
            name="spiritual_goals_image",
            field=models.ImageField(
                blank=True,
                help_text="Use a genuine, owner-approved portrait. Leave empty until one is supplied.",
                null=True,
                upload_to="landing/about-us/spiritual-goals/",
                verbose_name="Spiritual Goals Image",
            ),
        ),
        migrations.RunPython(seed_verified_portrait_on_local_storage, migrations.RunPython.noop),
    ]
