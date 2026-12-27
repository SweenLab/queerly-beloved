from django.conf import settings
from django.db import migrations, models


def initialize_setup(apps, schema_editor):
    User = apps.get_model(settings.AUTH_USER_MODEL)
    Setup = apps.get_model("accounts", "InstanceSetup")
    alias = schema_editor.connection.alias
    Setup.objects.using(alias).create(
        id=1, completed=User.objects.using(alias).exists(),
    )


class Migration(migrations.Migration):
    dependencies = [("accounts", "0001_initial")]
    operations = [
        migrations.CreateModel(
            name="InstanceSetup",
            fields=[
                ("id", models.PositiveSmallIntegerField(default=1, editable=False, primary_key=True, serialize=False)),
                ("completed", models.BooleanField(default=False)),
            ],
        ),
        migrations.RunPython(initialize_setup, migrations.RunPython.noop),
    ]
