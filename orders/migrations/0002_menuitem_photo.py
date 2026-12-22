from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('orders', '0001_initial')]
    operations = [
        migrations.AddField('menuitem', 'photo', models.ImageField(blank=True, default='', max_length=255, upload_to='menu')),
    ]
