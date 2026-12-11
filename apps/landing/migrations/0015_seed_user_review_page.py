import os
import shutil

from django.conf import settings
from django.db import migrations


def _ensure_media_file(dst_rel_path: str, src_abs_path: str):
    """Copy a file from repo seed assets to MEDIA_ROOT if it does not already exist."""
    media_root = getattr(settings, "MEDIA_ROOT", None) or os.path.join(
        settings.BASE_DIR, "media"
    )
    dst_abs_path = os.path.join(media_root, dst_rel_path)
    os.makedirs(os.path.dirname(dst_abs_path), exist_ok=True)
    if os.path.exists(src_abs_path) and not os.path.exists(dst_abs_path):
        shutil.copyfile(src_abs_path, dst_abs_path)
    return dst_rel_path


def create_user_review_seed(apps, schema_editor):
    User = apps.get_model("account", "User")
    UserReviewPage = apps.get_model("landing", "UserReviewPage")

    db_alias = schema_editor.connection.alias

    # Ensure there is at least one user to set as updated_by / author
    user = User.objects.using(db_alias).filter(is_superuser=True).order_by("id").first()
    if user is None:
        user = User.objects.using(db_alias).create(
            username="admin",
            first_name="admin",
            is_staff=True,
            is_superuser=True,
        )

    # Prepare seed assets absolute paths
    base_seed_path = os.path.join(settings.BASE_DIR, "apps", "landing", "seed_assets")
    user_review_seed = os.path.join(base_seed_path, "user_review")

    # Ensure media files exist and build relative paths
    hero_rel = _ensure_media_file(
        "landing/user-review/hero/hero_image.svg",
        os.path.join(user_review_seed, "hero_image.svg"),
    )

    # Create or fetch UserReviewPage
    page = UserReviewPage.objects.using(db_alias).first()
    if page is None:
        page = UserReviewPage.objects.using(db_alias).create(
            hero_image=hero_rel,
            hero_image_mobile=None,
            updated_by=user,
        )


def delete_user_review_seed(apps, schema_editor):
    UserReviewPage = apps.get_model("landing", "UserReviewPage")

    db_alias = schema_editor.connection.alias

    # Delete the created page(s) identified by hero image path
    page_qs = UserReviewPage.objects.using(db_alias).filter(
        hero_image__endswith="landing/user-review/hero/hero_image.svg"
    )
    for page in page_qs:
        page.delete()


class Migration(migrations.Migration):
    dependencies = [
        ("account", "0010_customeruserproxy"),
        ("landing", "0014_seed_about_us"),
        ("base", "0012_alter_faq_options"),
    ]

    operations = [
        migrations.RunPython(create_user_review_seed, delete_user_review_seed),
    ]
