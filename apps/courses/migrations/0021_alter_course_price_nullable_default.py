from django.db import migrations, models
import django.core.validators


class Migration(migrations.Migration):
    dependencies = [
        ("courses", "0020_alter_course_image"),
    ]

    operations = [
        migrations.AlterField(
            model_name="course",
            name="price",
            field=models.IntegerField(
                blank=True,
                default=0,
                null=True,
                validators=[django.core.validators.MinValueValidator(0)],
                verbose_name="Price",
            ),
        ),
    ]


