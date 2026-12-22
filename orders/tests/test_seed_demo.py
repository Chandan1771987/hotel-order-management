import io
import os
from unittest import mock

from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings

from accounts.models import User
from orders.models import Order


class SeedDemoTests(TestCase):
    def seed(self):
        output = io.StringIO()
        with mock.patch.dict(os.environ):
            os.environ.pop('ADMIN_EMAIL', None)
            os.environ.pop('ADMIN_PASSWORD', None)
            call_command('seed_demo', stdout=output)
        return output.getvalue()

    def test_adds_data_once(self):
        self.assertIn('Password for admin@example.com', self.seed())
        count = Order.objects.count()
        self.assertGreater(count, 500)
        self.assertTrue(User.objects.get().is_admin and User.objects.get().can_log_in)
        self.assertIn('already', self.seed())
        self.assertEqual(Order.objects.count(), count)

    @override_settings(TESTING=False, DEBUG=False)
    def test_refuses_to_run_in_production(self):
        with self.assertRaises(CommandError):
            self.seed()
        self.assertFalse(User.objects.exists())
