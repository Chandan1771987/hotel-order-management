from django.db import migrations
from django.db.models import F


def fill_totals(apps, schema_editor):
    apps.get_model('orders', 'Order').objects.update(total=F('unit_price') * F('quantity'))


class Migration(migrations.Migration):
    dependencies = [('orders', '0003_tax')]
    operations = [migrations.RunPython(fill_totals, migrations.RunPython.noop)]
