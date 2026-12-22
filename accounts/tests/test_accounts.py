import io
import re

import bcrypt
from django.core import mail
from django.core.management import CommandError, call_command
from django.test import TestCase
from django.utils import timezone

from accounts.models import User

PASSWORD = 'example-pass'


def make_user(email='staff@example.com', **fields):
    fields.setdefault('approved_at', timezone.now())
    return User.objects.create_user(email, PASSWORD, **fields)


class AccountTests(TestCase):
    def log_in(self, email, password=PASSWORD, **extra):
        return self.client.post('/users/sign_in', {'username': email, 'password': password, **extra})

    def is_logged_in(self):
        return self.client.get('/').status_code == 200

    def sign_up(self, **extra):
        data = {'email': 'New@Example.com', 'password1': PASSWORD, 'password2': PASSWORD, **extra}
        return self.client.post('/users/sign_up', data, follow=True)

    def test_pages_need_a_login(self):
        self.assertRedirects(self.client.get('/'), '/users/sign_in?next=/')

    def test_new_accounts_wait_for_approval(self):
        self.assertContains(self.sign_up(role='admin', approved_at='2026-01-01'), 'once an admin approves')
        user = User.objects.get(email='new@example.com')
        self.assertEqual((user.role, user.is_approved), ('staff', False))
        self.assertContains(self.log_in(user.email), 'needs to approve your account')
        self.assertFalse(self.is_logged_in())
        user.approve()
        self.log_in(user.email)
        self.assertTrue(self.is_logged_in())

    def test_wrong_password_does_not_reveal_a_waiting_account(self):
        make_user(approved_at=None)
        self.assertContains(self.log_in('staff@example.com', 'wrong'), 'Invalid email or password')

    def test_email_is_not_case_sensitive(self):
        make_user()
        self.log_in(' STAFF@example.com')
        self.assertTrue(self.is_logged_in())
        self.assertContains(self.client.post('/users/sign_out', follow=True), 'Log in')
        self.assertContains(self.sign_up(email='STAFF@example.com'), 'already registered')

    def test_deactivating_ends_the_open_session(self):
        user = make_user()
        self.log_in(user.email)
        User.objects.update(is_active=False)
        self.assertFalse(self.is_logged_in())
        self.assertContains(self.log_in(user.email), 'deactivated')

    def test_remember_me(self):
        make_user()
        self.log_in('staff@example.com')
        self.assertTrue(self.client.session.get_expire_at_browser_close())
        self.client.logout()
        self.log_in('staff@example.com', remember_me='on')
        self.assertFalse(self.client.session.get_expire_at_browser_close())

    def test_rails_passwords_work_and_are_upgraded(self):
        user = make_user()
        long_password = 'x' * 100
        for password in (PASSWORD, long_password):
            hashed = bcrypt.hashpw(password.encode()[:72], bcrypt.gensalt(4, prefix=b'2a')).decode()
            User.objects.update(password=f'bcrypt${hashed}')
            self.log_in(user.email, 'wrong')
            self.assertFalse(self.is_logged_in())
            self.log_in(user.email, password)
            self.assertTrue(self.is_logged_in())
            user.refresh_from_db()
            self.assertFalse(user.password.startswith('bcrypt$'))
            self.client.logout()

    def test_password_reset(self):
        make_user()
        self.client.post('/users/password/new', {'email': 'staff@example.com'})
        path = re.search(r'http://testserver(\S+)', mail.outbox[0].body)[1]
        page = self.client.get(path, follow=True)
        self.client.post(page.redirect_chain[-1][0], {'new_password1': 'changed-pass', 'new_password2': 'changed-pass'})
        self.log_in('staff@example.com', 'changed-pass')
        self.assertTrue(self.is_logged_in())
        self.assertContains(self.client.get(path), 'already used')

    def test_editing_the_account_needs_the_current_password(self):
        user = make_user()
        self.client.force_login(user)
        change = {'email': 'moved@example.com', 'new_password': 'changed-pass', 'confirm_password': 'changed-pass'}
        self.assertContains(self.client.post('/users/edit', {**change, 'current_password': 'no'}), 'not your current')
        self.client.post('/users/edit', {**change, 'current_password': PASSWORD})
        user.refresh_from_db()
        self.assertEqual(user.email, 'moved@example.com')
        self.assertTrue(user.check_password('changed-pass'))
        self.assertTrue(self.is_logged_in())

    def test_cancelling_the_account(self):
        self.client.force_login(make_user())
        self.assertEqual(self.client.get('/users/cancel').status_code, 405)
        self.client.post('/users/cancel')
        self.assertFalse(User.objects.exists())

    def test_grant_admin(self):
        user = make_user(approved_at=None, is_active=False)
        call_command('grant_admin', 'STAFF@example.com', stdout=io.StringIO())
        user.refresh_from_db()
        self.assertTrue(user.is_admin and user.can_log_in)
        with self.assertRaises(CommandError):
            call_command('grant_admin', 'nobody@example.com')
