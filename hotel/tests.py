import re
import stat
import tempfile
from pathlib import Path

from django.conf import settings
from django.contrib.staticfiles import finders
from django.test import SimpleTestCase, TestCase

from .secret import saved_secret_key


class SecretKeyTests(SimpleTestCase):
    def test_a_key_is_made_once_and_kept_private(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, 'secret_key')
            key = saved_secret_key(path)
            self.assertGreaterEqual(len(key), 50)
            self.assertEqual(saved_secret_key(path), key)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            self.assertNotEqual(saved_secret_key(Path(folder, 'another')), key)

    def test_an_empty_file_is_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, 'secret_key')
            path.touch()
            with self.assertRaises(RuntimeError):
                saved_secret_key(path)


class OfflineTests(TestCase):
    def test_pages_use_no_other_site(self):
        templates = list(Path(settings.BASE_DIR, 'templates').rglob('*.html'))
        self.assertTrue(templates)
        for path in [*templates, *Path(settings.BASE_DIR, 'static').rglob('*.css')]:
            with self.subTest(path=path.name):
                self.assertNotRegex(path.read_text(), r'(?:src|href)="(?:https?:)?//|(?:url\(|@import)[^;)]*https?:')

    def test_every_static_file_exists_and_needs_no_login(self):
        names = set()
        for path in Path(settings.BASE_DIR, 'templates').rglob('*.html'):
            names.update(re.findall(r"{% static '([^']+)' %}", path.read_text()))
        self.assertGreaterEqual(len(names), 6)
        for name in names:
            with self.subTest(name=name):
                self.assertTrue(finders.find(name))
                self.assertEqual(self.client.get(f'/static/{name}').status_code, 200)
