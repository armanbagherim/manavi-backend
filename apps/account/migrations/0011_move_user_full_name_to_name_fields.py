from django.db import migrations


def split_full_name(apps, schema_editor):
    User = apps.get_model("account", "User")

    users = User.objects.exclude(full_name__isnull=True).exclude(full_name="")
    for user in users.iterator():
        full_name = " ".join(user.full_name.split())
        if not full_name:
            continue

        first_name, _, last_name = full_name.partition(" ")
        update_fields = []

        if not user.first_name:
            user.first_name = first_name
            update_fields.append("first_name")

        if not user.last_name:
            user.last_name = last_name
            update_fields.append("last_name")

        if update_fields:
            user.save(update_fields=update_fields)


def join_full_name(apps, schema_editor):
    User = apps.get_model("account", "User")

    for user in User.objects.all().iterator():
        full_name = " ".join(part for part in [user.first_name, user.last_name] if part).strip()
        if full_name:
            user.full_name = full_name
            user.save(update_fields=["full_name"])


class Migration(migrations.Migration):
    dependencies = [
        ("account", "0010_customeruserproxy"),
    ]

    operations = [
        migrations.RunPython(split_full_name, join_full_name),
        migrations.RemoveField(
            model_name="user",
            name="full_name",
        ),
    ]
