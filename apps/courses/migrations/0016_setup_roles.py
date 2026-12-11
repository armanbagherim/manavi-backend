# Generated manually on 2025-01-27

from django.db import migrations


def setup_roles_migration(apps, schema_editor):
    """
    Create Teacher and Writer groups with their permissions using the existing setup_roles function
    """
    # Import the setup_roles function from core.roles
    from core.roles import setup_roles

    # Call the existing function
    setup_roles()


def reverse_setup_roles(apps, schema_editor):
    """
    Remove Teacher and Writer groups
    """
    Group = apps.get_model("auth", "Group")
    Group.objects.filter(name__in=["Teacher", "Writer"]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("courses", "0015_alter_course_description"),
        ("blog", "0001_initial"),  # Make sure blog app is available
        ("auth", "__first__"),  # Make sure auth app is available
        ("contenttypes", "__first__"),  # Make sure contenttypes app is available
    ]

    operations = [
        migrations.RunPython(setup_roles_migration, reverse_setup_roles),
    ]
