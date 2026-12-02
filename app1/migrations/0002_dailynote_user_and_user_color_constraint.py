from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def assign_legacy_notes_to_first_user(apps, schema_editor):
    daily_note_model = apps.get_model("app1", "DailyNote")
    user_model = apps.get_model(*settings.AUTH_USER_MODEL.split("."))
    database = schema_editor.connection.alias
    first_user = user_model.objects.using(database).order_by("pk").first()
    if first_user is not None:
        daily_note_model.objects.using(database).filter(user__isnull=True).update(
            user_id=first_user.pk
        )


class Migration(migrations.Migration):

    dependencies = [
        ("app1", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="dailynote",
            name="unique_note_color_per_date",
        ),
        migrations.AddField(
            model_name="dailynote",
            name="user",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="daily_notes",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RunPython(
            assign_legacy_notes_to_first_user,
            migrations.RunPython.noop,
        ),
        migrations.AddConstraint(
            model_name="dailynote",
            constraint=models.UniqueConstraint(
                fields=("user", "note_date", "color"),
                name="unique_note_color_per_user_date",
            ),
        ),
    ]
