import io
import tempfile
from importlib import import_module

from django.apps import apps
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TestCase, override_settings
from PIL import Image

from accounts.models import User
from orders.models import MenuItem, Order

from .factories import make_item, make_order, make_user

adopt = import_module('orders.migrations.0003_adopt_rails_data')
adopt_passwords = import_module('accounts.migrations.0002_adopt_rails_passwords')


class Editor:
    connection = connection


def png():
    image = io.BytesIO()
    Image.new('RGB', (2, 2)).save(image, 'PNG')
    return SimpleUploadedFile('dosa.png', image.getvalue(), 'image/png')


class PhotoTests(TestCase):
    def test_uploading_and_refusing_other_files(self):
        self.client.force_login(make_user())
        data = {'name': 'Dosa', 'price': '60', 'available': 'on'}
        with tempfile.TemporaryDirectory() as folder, override_settings(MEDIA_ROOT=folder):
            fake = SimpleUploadedFile('dosa.png', b'<script></script>', 'image/png')
            self.assertContains(self.client.post('/menu_items/new', {**data, 'photo': fake}), 'valid image')
            self.client.post('/menu_items/new', {**data, 'photo': png()})
            item = MenuItem.objects.get()
            self.assertTrue(item.photo.storage.exists(item.photo.name))
            self.assertContains(self.client.get('/menu_items'), item.photo.url)


class RailsDataTests(TestCase):
    def test_password_hashes_are_labelled_once(self):
        user = make_user()
        User.objects.update(password='$2a$11$abc')
        for _ in range(2):
            adopt_passwords.label_bcrypt_hashes(apps, Editor)
        user.refresh_from_db()
        self.assertEqual(user.password, 'bcrypt$$2a$11$abc')

    def test_links_to_deleted_records_are_cleared(self):
        kept, orphan = make_order(), make_order()
        with connection.constraint_checks_disabled():
            Order.objects.filter(pk=orphan.pk).update(menu_item_id=99999)
        adopt.clear_links_to_deleted_records(apps, Editor)
        orphan, kept = Order.objects.get(pk=orphan.pk), Order.objects.get(pk=kept.pk)
        self.assertIsNone(orphan.menu_item)
        self.assertIsNotNone(orphan.customer)
        self.assertIsNotNone(kept.menu_item)
        self.client.force_login(make_user(role='admin'))
        for path in ('/orders', f'/orders/{orphan.pk}', '/admin', '/admin/analytics', '/admin/popular_items'):
            self.assertEqual(self.client.get(path).status_code, 200, path)
        self.assertTrue(orphan.move_to('preparing'))

    def test_a_fresh_database_has_no_rails_photos_to_link(self):
        make_item()
        adopt.link_active_storage_photos(apps, Editor)
        self.assertEqual(MenuItem.objects.get().photo.name, '')
