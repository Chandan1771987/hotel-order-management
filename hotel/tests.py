import stat
import tempfile
from pathlib import Path

from django.test import SimpleTestCase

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
