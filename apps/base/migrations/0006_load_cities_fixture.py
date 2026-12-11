import os

from django.conf import settings
from django.core.management import call_command
from django.db import migrations

fixture_file = "cities_fixture.json"
fixture_path = os.path.join(settings.BASE_DIR, "fixtures", fixture_file)


def load_fixture(apps, schema_editor):
    call_command("loaddata", fixture_path, app_label="base")


class Migration(migrations.Migration):
    dependencies = [
        ("base", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(load_fixture, reverse_code=migrations.RunPython.noop),
    ]
