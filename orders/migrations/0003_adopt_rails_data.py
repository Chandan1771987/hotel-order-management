from django.core.files.storage import FileSystemStorage, default_storage
from django.db import migrations
from django.db.models import Exists, OuterRef

TEXT_COLUMNS = {
    'MenuItem': ['name', 'description'],
    'Customer': [
        'name', 'last_name', 'house_no', 'street', 'area', 'city', 'state', 'pincode', 'landmark', 'email', 'phone_no',
    ],
    'Order': ['order_type'],
    'Payment': ['payment_type', 'transaction_id'],
}


def fill_empty_columns(apps, schema_editor):
    """Rails allowed NULL in these columns. The Django models do not."""
    for model_name, columns in TEXT_COLUMNS.items():
        model = apps.get_model('orders', model_name)
        for column in columns:
            model.objects.filter(**{f'{column}__isnull': True}).update(**{column: ''})
    apps.get_model('orders', 'Order').objects.filter(quantity__isnull=True).update(quantity=0)
    for model_name in ('Payment', 'Delivery'):
        apps.get_model('orders', model_name).objects.filter(status__isnull=True).update(status='pending')


def clear_links_to_deleted_records(apps, schema_editor):
    Order = apps.get_model('orders', 'Order')
    for column, model_name in (('menu_item', 'MenuItem'), ('customer', 'Customer')):
        target = apps.get_model('orders', model_name).objects.filter(pk=OuterRef(f'{column}_id'))
        orphans = Order.objects.filter(~Exists(target), **{f'{column}__isnull': False})
        Order.objects.filter(pk__in=list(orphans.values_list('pk', flat=True))).update(**{column: None})


def link_active_storage_photos(apps, schema_editor):
    connection = schema_editor.connection
    if 'active_storage_attachments' not in connection.introspection.table_names():
        return
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT attachments.record_id, blobs.{key}
            FROM active_storage_attachments attachments
            INNER JOIN active_storage_blobs blobs ON blobs.id = attachments.blob_id
            WHERE attachments.record_type = 'MenuItem' AND attachments.name = 'avatar'
        """.format(key=connection.ops.quote_name('key')))
        photos = cursor.fetchall()

    on_disk = isinstance(default_storage, FileSystemStorage)
    MenuItem = apps.get_model('orders', 'MenuItem')
    for item_id, key in photos:
        # Active Storage nests files on disk by the first characters of the key, but not on S3.
        MenuItem.objects.filter(pk=item_id).update(photo=f'{key[:2]}/{key[2:4]}/{key}' if on_disk else key)


class Migration(migrations.Migration):
    dependencies = [('orders', '0002_menuitem_photo')]
    operations = [
        migrations.RunPython(fill_empty_columns, migrations.RunPython.noop),
        migrations.RunPython(clear_links_to_deleted_records, migrations.RunPython.noop),
        migrations.RunPython(link_active_storage_photos, migrations.RunPython.noop),
    ]
