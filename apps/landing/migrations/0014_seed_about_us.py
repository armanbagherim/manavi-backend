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


LOREM_P = "<p>لورم ایپسوم متن ساختگی با تولید سادگی نامفهوم از صنعت چاپ و با استفاده از طراحان گرافیک است. چاپگرها و متون بلکه روزنامه و مجله در ستون و سطرآنچنان که لازم است و برای شرایط فعلی تکنولوژی مورد نیاز و کاربردهای متنوع با هدف بهبود ابزارهای کاربردی می باشد. کتابهای زیادی در شصت و سه درصد گذشته، حال و آینده شناخت فراوان جامعه و متخصصان را می طلبد تا با نرم افزارها شناخت بیشتری را برای طراحان رایانه ای علی الخصوص طراحان خلاقی و فرهنگ پیشرو در زبان فارسی ایجاد کرد. در این صورت می توان امید داشت که تمام و دشواری موجود در ارائه راهکارها و شرایط سخت تایپ به پایان رسد وزمان مورد نیاز شامل حروفچینی دستاوردهای اصلی و جوابگوی سوالات پیوسته اهل دنیای موجود طراحی اساسا مورد استفاده قرار گیرد.</p>"


def create_about_us_seed(apps, schema_editor):
    User = apps.get_model("account", "User")
    AboutUs = apps.get_model("landing", "AboutUs")
    Banner = apps.get_model("base", "Banner")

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
    about_seed = os.path.join(base_seed_path, "about_us")

    # Ensure media files exist and build relative paths
    hero_rel = _ensure_media_file(
        "landing/about-us/hero/hero_image.svg",
        os.path.join(about_seed, "hero_image.svg"),
    )
    about_video_rel = _ensure_media_file(
        "landing/about-us/videos/about_video_placeholder.svg",
        os.path.join(about_seed, "about_video_placeholder.svg"),
    )

    # Our goals banners (create from seed assets if present)
    our_goal1_rel = _ensure_media_file(
        "base/banner/image/about-us/our_goal1.svg",
        os.path.join(about_seed, "our_goal1.svg"),
    )

    # Create or fetch AboutUs and relate banners
    about_us = AboutUs.objects.using(db_alias).first()
    if about_us is None:
        about_us = AboutUs.objects.using(db_alias).create(
            hero_image=hero_rel,
            hero_image_mobile=None,
            journey_start_summary=LOREM_P,
            about=LOREM_P,
            about_video=about_video_rel,
            our_mission=LOREM_P,
            updated_by=user,
        )

    # Create/get Banners and relate
    our_goal1_banner, _ = Banner.objects.using(db_alias).get_or_create(
        image=our_goal1_rel,
        defaults={"content": LOREM_P},
    )

    about_us.our_goals.add(our_goal1_banner)
    # Trigger auto_now on update_date
    about_us.save(update_fields=["update_date"])  # trigger auto_now


def delete_about_us_seed(apps, schema_editor):
    AboutUs = apps.get_model("landing", "AboutUs")
    Banner = apps.get_model("base", "Banner")
    db_alias = schema_editor.connection.alias

    # Remove relations and delete the created AboutUs (heuristic by hero image path)
    about_qs = AboutUs.objects.using(db_alias).filter(
        hero_image__endswith="landing/about-us/hero/hero_image.svg"
    )
    for about in about_qs:
        about.our_goals.clear()
        about.delete()

    # Delete seeded goal banners
    Banner.objects.using(db_alias).filter(
        image__endswith="base/banner/image/about-us/our_goal1.svg"
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("account", "0010_customeruserproxy"),
        ("landing", "0013_seed_default_landing"),
        ("base", "0012_alter_faq_options"),
    ]

    operations = [
        migrations.RunPython(create_about_us_seed, delete_about_us_seed),
    ]
