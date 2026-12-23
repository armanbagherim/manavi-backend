from django.db import migrations, models
import django.core.validators


class Migration(migrations.Migration):
    dependencies = [("landing", "0026_refine_homepage_content")]

    operations = [
        migrations.AddField(
            model_name="landing",
            name="support_heading",
            field=models.CharField(blank=True, default="حمایت از مسیر شکرگزاری", max_length=180, verbose_name="عنوان باکس همراهی"),
        ),
        migrations.AddField(
            model_name="landing",
            name="support_description",
            field=models.TextField(blank=True, default="", verbose_name="متن باکس همراهی"),
        ),
        migrations.AddField(
            model_name="landing",
            name="support_audio",
            field=models.FileField(
                blank=True,
                null=True,
                upload_to="landing/support/",
                validators=[django.core.validators.FileExtensionValidator(allowed_extensions=["mp3", "wav", "ogg", "m4a", "aac", "flac", "opus", "webm"])],
                verbose_name="فایل صوتی باکس همراهی",
            ),
        ),
        migrations.AddField(
            model_name="landing",
            name="support_is_visible",
            field=models.BooleanField(default=True, verbose_name="نمایش باکس همراهی"),
        ),
    ]
