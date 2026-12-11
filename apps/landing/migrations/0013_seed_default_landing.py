import os
import shutil

from django.conf import settings
from django.db import migrations

from apps.courses.constant import SystemCategories

faqs = [
    {
        "question": "مدرسه ی معنوی دقیقا چیست؟",
        "answer": "مدرسه معنوی فضایی‌ست برای رشد درونی، شکرگزاری، شناخت خود و تجربه‌ی آرامش عمیق. در این فضا، از طریق دوره‌ها، جلسات آنلاین و محتوای راهنما، یاد می‌گیریم چطور با خود و زندگی‌مان ارتباطی روشن‌تر و صادقانه‌تر داشته باشیم",
    },
    {
        "question": "آیا برای استفاده از پلتفرم باید اعتقادات خاصی داشته باشیم؟",
        "answer": "پاسخ تست",
    },
    {"question": "سالانه چند همایش برگزار میشود؟", "answer": "پاسخ تست"},
    {"question": "آیا جلسات حضوری هم برگزار میشود؟", "answer": "پاسخ تست"},
    {
        "question": "جلسات آنلاین شکرگزاری چه زمان هایی برگزار میشود؟",
        "answer": "پاسخ تست",
    },
    {
        "question": "جلسات آنلاین شکرگزاری چه زمان هایی برگزار میشه؟",
        "answer": "پاسخ تست",
    },
    {"question": "چطور در جلسات آنلاین شرکت کنم؟", "answer": "پاسخ تست"},
]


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


def create_default_landing(apps, schema_editor):
    User = apps.get_model("account", "User")
    Landing = apps.get_model("landing", "Landing")
    Course = apps.get_model("courses", "Course")
    CourseCategory = apps.get_model("courses", "Category")
    Banner = apps.get_model("base", "Banner")
    FAQ = apps.get_model("base", "FAQ")
    Product = apps.get_model("shop", "Product")
    ProductCategory = apps.get_model("shop", "Category")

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
    landing_seed = os.path.join(base_seed_path, "landing")
    course_seed = os.path.join(base_seed_path, "course")
    shop_seed = os.path.join(base_seed_path, "shop")
    seminar_seed = os.path.join(base_seed_path, "seminar")

    # Ensure media files exist and build relative paths for ImageFields
    banner_rel = _ensure_media_file(
        "landing/banner/banner.svg", os.path.join(landing_seed, "banner.svg")
    )
    hero_rel = _ensure_media_file(
        "landing/hero-image/hero_image.svg",
        os.path.join(landing_seed, "hero_image.svg"),
    )
    hero_mobile_rel = hero_rel  # reuse same image for mobile

    podcast_img_rel = _ensure_media_file(
        "courses/images/podcast.svg", os.path.join(course_seed, "podcast.svg")
    )
    special_img_rel = _ensure_media_file(
        "courses/images/special_course.svg",
        os.path.join(course_seed, "special_course.svg"),
    )
    discussion_img_rel = _ensure_media_file(
        "courses/images/discussion.svg", os.path.join(course_seed, "discussion.svg")
    )
    product_img_rel = _ensure_media_file(
        "products/product.svg", os.path.join(shop_seed, "product.svg")
    )

    # Prepare banner assets for base.Banner
    seminar_banner_rel = _ensure_media_file(
        "base/banner/image/seminar/banner.svg", os.path.join(seminar_seed, "banner.svg")
    )
    seminar1_rel = _ensure_media_file(
        "base/banner/image/seminar/seminar1.svg",
        os.path.join(seminar_seed, "seminar1.svg"),
    )
    seminar2_rel = _ensure_media_file(
        "base/banner/image/seminar/seminar2.svg",
        os.path.join(seminar_seed, "seminar2.svg"),
    )
    seminar3_rel = _ensure_media_file(
        "base/banner/image/seminar/seminar3.svg",
        os.path.join(seminar_seed, "seminar3.svg"),
    )
    we_are_with_you_rel = _ensure_media_file(
        "base/banner/image/landing/we_are_with_you.svg",
        os.path.join(base_seed_path, "landing", "we_are_with_you.svg"),
    )

    # Ensure categories for courses based on SystemCategories
    podcast_cat, _ = CourseCategory.objects.using(db_alias).get_or_create(
        slug=SystemCategories.podcast.value[1],
        defaults={
            "title": SystemCategories.podcast.value[0],
            "is_active": True,
        },
    )
    special_cat, _ = CourseCategory.objects.using(db_alias).get_or_create(
        slug=SystemCategories.special_course.value[1],
        defaults={
            "title": SystemCategories.special_course.value[0],
            "is_active": True,
        },
    )
    discussion_cat, _ = CourseCategory.objects.using(db_alias).get_or_create(
        slug=SystemCategories.discussion.value[1],
        defaults={
            "title": SystemCategories.discussion.value[0],
            "is_active": True,
        },
    )

    # Create courses (idempotent by slug)
    podcast_course, _ = Course.objects.using(db_alias).get_or_create(
        slug="seed-podcast-course",
        defaults={
            "title": "پادکست نمونه",
            "sub_title": "یک پادکست آموزشی نمونه",
            "description": "این یک پادکست نمونه برای صفحه فرود است.",
            "author": user,
            "category": podcast_cat,
            "type": "online",
            "status": "upcoming",
            "level": "beginner",
            "image": podcast_img_rel,
            "price": 1_000,
            "is_active": True,
        },
    )

    special_course, _ = Course.objects.using(db_alias).get_or_create(
        slug="seed-special-course",
        defaults={
            "title": "دوره ویژه نمونه",
            "sub_title": "یک دوره آموزشی ویژه",
            "description": "این یک دوره ویژه نمونه برای صفحه فرود است.",
            "author": user,
            "category": special_cat,
            "type": "online",
            "status": "upcoming",
            "level": "beginner",
            "image": special_img_rel,
            "price": 100_000,
            "is_active": True,
        },
    )

    discussion_course, _ = Course.objects.using(db_alias).get_or_create(
        slug="seed-discussion-course",
        defaults={
            "title": "گفت‌وگوی آنلاین نمونه",
            "sub_title": "یک گفت‌وگوی آنلاین",
            "description": "این یک گفت‌وگوی آنلاین نمونه برای صفحه فرود است.",
            "author": user,
            "category": discussion_cat,
            "type": "online",
            "status": "upcoming",
            "level": "beginner",
            "image": discussion_img_rel,
            "price": 0,
            "is_active": True,
        },
    )

    # Create a product category and product
    product_category, _ = ProductCategory.objects.using(db_alias).get_or_create(
        slug="seed-default-category",
        defaults={"title": "دسته‌بندی پیش‌فرض", "is_active": True},
    )
    product, _ = Product.objects.using(db_alias).get_or_create(
        slug="seed-product",
        defaults={
            "title": "محصول نمونه",
            "sub_title": "یک محصول فروشگاهی نمونه",
            "description": "این یک محصول نمونه برای صفحه فرود است.",
            "image": product_img_rel,
            "is_active": True,
            "type": "physical",
            "category": product_category,
            "price": 25_000,
            "quantity": 10,
        },
    )

    # Create or fetch landing and relate
    landing = Landing.objects.using(db_alias).first()
    if landing is None:
        landing = Landing.objects.using(db_alias).create(
            banner=banner_rel,
            hero_image=hero_rel,
            hero_image_mobile=hero_mobile_rel,
            total_podcasts=1,
            total_free_courses=1,
            total_students=1,
            total_videos=1,
            updated_by=user,
        )
    # Create/get Banner objects and relate
    seminar_banner, _ = Banner.objects.using(db_alias).get_or_create(
        image=seminar_banner_rel,
        defaults={"content": ""},
    )
    seminar1, _ = Banner.objects.using(db_alias).get_or_create(
        image=seminar1_rel,
        defaults={"url": "https://www.google.com/"},
    )
    seminar2, _ = Banner.objects.using(db_alias).get_or_create(
        image=seminar2_rel,
        defaults={"url": "https://www.google.com/"},
    )
    seminar3, _ = Banner.objects.using(db_alias).get_or_create(
        image=seminar3_rel,
        defaults={"url": "https://www.google.com/"},
    )
    we_are_with_you_banner, _ = Banner.objects.using(db_alias).get_or_create(
        image=we_are_with_you_rel,
        defaults={"content": ""},
    )
    landing.seminar_banners.add(seminar_banner)
    landing.seminars.add(seminar1, seminar2, seminar3)
    landing.we_are_with_you_banners.add(we_are_with_you_banner)

    # Create/get FAQs and relate to landing
    faq_objects = []
    for index, item in enumerate(faqs):
        faq_obj, _ = FAQ.objects.using(db_alias).get_or_create(
            question=item["question"],
            defaults={
                "answer": item.get("answer", ""),
                "priority": index,
                "is_active": True,
            },
        )
        faq_objects.append(faq_obj)
    if faq_objects:
        landing.faqs.add(*faq_objects)
    landing.products.add(product)
    landing.podcasts.add(podcast_course)
    landing.special_courses.add(special_course)
    landing.discussions.add(discussion_course)
    landing.save(update_fields=["updated_at"])  # trigger auto_now


def delete_default_landing(apps, schema_editor):
    Landing = apps.get_model("landing", "Landing")
    Course = apps.get_model("courses", "Course")
    Banner = apps.get_model("base", "Banner")
    FAQ = apps.get_model("base", "FAQ")
    Product = apps.get_model("shop", "Product")
    db_alias = schema_editor.connection.alias

    # Remove relations and delete the created landing
    landing_qs = Landing.objects.using(db_alias).filter(
        banner__endswith="landing/banner/banner.svg"
    )
    for landing in landing_qs:
        landing.products.clear()
        landing.podcasts.clear()
        landing.special_courses.clear()
        landing.discussions.clear()
        landing.delete()

    # Delete seeded courses and product
    Course.objects.using(db_alias).filter(
        slug__in=[
            "seed-podcast-course",
            "seed-special-course",
            "seed-discussion-course",
        ]
    ).delete()
    Product.objects.using(db_alias).filter(slug="seed-product").delete()

    # Delete seeded banners
    Banner.objects.using(db_alias).filter(
        image__endswith="base/banner/image/seminar/banner.svg"
    ).delete()
    Banner.objects.using(db_alias).filter(
        image__endswith="base/banner/image/seminar/seminar1.svg"
    ).delete()
    Banner.objects.using(db_alias).filter(
        image__endswith="base/banner/image/seminar/seminar2.svg"
    ).delete()
    Banner.objects.using(db_alias).filter(
        image__endswith="base/banner/image/seminar/seminar3.svg"
    ).delete()
    Banner.objects.using(db_alias).filter(
        image__endswith="base/banner/image/landing/we_are_with_you.svg"
    ).delete()

    # Delete seeded FAQs by question
    faq_questions = [item["question"] for item in faqs]
    if faq_questions:
        FAQ.objects.using(db_alias).filter(question__in=faq_questions).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("account", "0010_customeruserproxy"),
        ("landing", "0012_landing_discussions_landing_podcasts_and_more"),
        ("courses", "0017_seed_course_categories"),
        ("shop", "0003_product_rich_content_alter_product_description"),
        ("base", "0012_alter_faq_options"),
    ]

    operations = [
        migrations.RunPython(create_default_landing, delete_default_landing),
    ]
