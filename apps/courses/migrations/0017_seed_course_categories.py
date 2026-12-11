# -*- coding: utf-8 -*-
from django.db import migrations

from apps.courses.constant import SystemCategories


def seed_categories(apps, schema_editor):
    Category = apps.get_model("courses", "Category")
    entries = [
        SystemCategories.podcast,
        SystemCategories.special_course,
        SystemCategories.discussion,
    ]

    for category in entries:
        Category.objects.get_or_create(
            slug=category.value[1],
            defaults={
                "title": category.value[0],
                "is_active": True,
            },
        )


def unseed_categories(apps, schema_editor):
    Category = apps.get_model("courses", "Category")
    slugs = [
        SystemCategories.podcast.value[1],
        SystemCategories.special_course.value[1],
        SystemCategories.discussion.value[1],
    ]
    Category.objects.filter(slug__in=slugs).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("courses", "0016_setup_roles"),
    ]

    operations = [
        migrations.RunPython(seed_categories, unseed_categories),
    ]
