from django.db import migrations


def keep_current_settings(apps, schema_editor):
    """Installations from before hotel settings existed showed rupees and Indian time."""
    if apps.get_model('accounts', 'User').objects.exists():
        apps.get_model('hotels', 'Hotel').objects.get_or_create(
            pk=1, defaults={'country': 'IN', 'currency': 'INR', 'time_zone': 'Asia/Kolkata'},
        )


class Migration(migrations.Migration):
    dependencies = [('hotels', '0001_initial'), ('accounts', '0001_initial')]
    operations = [migrations.RunPython(keep_current_settings, migrations.RunPython.noop)]
