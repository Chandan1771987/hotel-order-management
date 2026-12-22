from django.db import migrations
from django.db.models import Value
from django.db.models.functions import Concat


def label_bcrypt_hashes(apps, schema_editor):
    """Devise stores a bare bcrypt hash. Django expects the algorithm name in front of it."""
    User = apps.get_model('accounts', 'User')
    User.objects.filter(password__startswith='$2').update(password=Concat(Value('bcrypt$'), 'password'))


class Migration(migrations.Migration):
    dependencies = [('accounts', '0001_initial')]
    operations = [migrations.RunPython(label_bcrypt_hashes, migrations.RunPython.noop)]
