import io
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image

from orders.models import MenuItem

from .factories import make_user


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
            shown = self.client.get(item.photo.url)
            self.assertEqual((shown.status_code, shown['Content-Type']), (200, 'image/png'))
            self.assertTrue(b''.join(shown).startswith(b'\x89PNG'))
            self.assertEqual(self.client.get('/media/missing.png').status_code, 404)
            self.client.logout()
            self.assertEqual(self.client.get(item.photo.url).status_code, 302)
