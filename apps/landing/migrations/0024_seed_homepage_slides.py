from django.db import migrations


def seed_slides(apps, schema_editor):
    alias = schema_editor.connection.alias
    Slider = apps.get_model("landing", "Slider")
    Slide = apps.get_model("landing", "SliderItem")
    Landing = apps.get_model("landing", "Landing")
    # Never replace slides configured by an administrator.
    if Slider.objects.using(alias).exists():
        return
    landing = Landing.objects.using(alias).first()
    if not landing:
        return
    slides = []
    if landing.hero_image:
        slides.append({
            "title": landing.hero_heading,
            "description": landing.hero_description,
            "image": str(landing.hero_image),
            "primary_button_text": landing.hero_primary_label,
            "primary_button_url": landing.hero_primary_url,
        })
    for course in landing.special_courses.using(alias).exclude(image="").exclude(image__isnull=True).order_by("id")[:3 - len(slides)]:
        slides.append({
            "title": course.title,
            "description": course.sub_title or "",
            "image": str(course.image),
            "primary_button_text": "مشاهده دوره",
            "primary_button_url": f"/courses/{course.pk}/{course.slug}",
        })
    if not slides:
        return
    slider = Slider.objects.using(alias).create(name="بنرهای صفحه اصلی", is_active=True, auto_play=False)
    for order, values in enumerate(slides):
        Slide.objects.using(alias).create(slider=slider, sort_order=order, is_active=True, **values)


class Migration(migrations.Migration):
    dependencies = [("landing", "0023_landing_introduction_text")]
    operations = [migrations.RunPython(seed_slides, migrations.RunPython.noop)]
