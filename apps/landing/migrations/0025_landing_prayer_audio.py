import django.core.validators
from django.db import migrations, models


PRAYER_TEXT = "بارالها، بار پروردگارا برای تمام ناسپاسی‌ها، ناشکری‌ها، نابندگی‌ها و گناهان خود، خانواده‌مان، گذشتگان‌مان و تمام مردم دنیا، از تو عذرخواهیم و توبه به درگاه تو می‌آوریم و طلب عفو و رحمت و مغفرت و عافیت و بخشش و هدایت و نجات داریم توبه ما را بپذیر که در توبه‌پذیری بی‌مثل و مانند، و بزرگوار و کریم و لطیف و سریع و وسیع و کبیری"


def seed_prayer(apps, schema_editor):
    Landing = apps.get_model("landing", "Landing")
    # Replace the previous default slogan, not text already customized by an admin.
    Landing.objects.using(schema_editor.connection.alias).filter(
        hero_heading="آموزش معنوی و طریق شکرگزاری",
        hero_subtitle="",
        hero_description="",
    ).update(
        hero_heading="دعای شکرگزاری",
        hero_subtitle="با این دعا، برای خود، خانواده، گذشتگان و همه مردم دنیا طلب بخشش، رحمت و هدایت می‌کنیم.",
        hero_description=PRAYER_TEXT,
    )


class Migration(migrations.Migration):
    dependencies = [("landing", "0024_seed_homepage_slides")]
    operations = [
        migrations.AddField(
            model_name="landing",
            name="hero_audio",
            field=models.FileField(
                blank=True,
                null=True,
                upload_to="landing/prayer/",
                verbose_name="فایل صوتی دعای شکرگزاری",
                validators=[django.core.validators.FileExtensionValidator(
                    allowed_extensions=["mp3", "wav", "ogg", "m4a", "aac", "flac", "opus", "webm"],
                )],
            ),
        ),
        migrations.RunPython(seed_prayer, migrations.RunPython.noop),
    ]
