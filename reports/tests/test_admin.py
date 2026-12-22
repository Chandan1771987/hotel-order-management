from django.test import TestCase

from accounts.models import User
from orders.tests.factories import make_order, make_user


class AdminTests(TestCase):
    def setUp(self):
        self.admin = make_user(role='admin', email='admin@example.com')
        self.client.force_login(self.admin)

    def act(self, user, action):
        response = self.client.post(f'/admin/users/{user.pk}', {'action': action}, follow=True)
        user.refresh_from_db()
        return response

    def test_dashboard(self):
        order = make_order(quantity=2, paid=True)
        response = self.client.get('/admin')
        self.assertContains(response, '$120.00', count=4)
        self.assertContains(response, 'Nothing to compare with: yesterday')
        self.assertContains(response, f'/orders/{order.pk}/status')

    def test_empty_dashboard(self):
        self.assertContains(self.client.get('/admin'), 'No orders are waiting.')

    def test_staff_are_turned_away(self):
        member = make_user()
        self.client.force_login(member)
        for path in ('/admin', '/admin/users'):
            self.assertRedirects(self.client.get(path), '/')
        self.act(member, 'make_admin')
        self.assertFalse(member.is_admin)
        self.assertNotContains(self.client.get('/orders'), 'href="/admin"')

    def test_approving_a_new_account(self):
        waiting = make_user(email='zed@example.com', approved_at=None)
        make_user(email='amy@example.com')
        self.assertContains(self.client.get('/admin'), '1 new account waiting for approval')
        self.assertEqual(self.client.get('/admin/users').context['page'][0], waiting)
        self.assertContains(self.act(waiting, 'approve'), 'zed@example.com can now log in')
        self.assertTrue(waiting.can_log_in)

    def test_changing_access(self):
        member = make_user()
        for action, role, active in (
            ('make_admin', 'admin', True), ('make_staff', 'staff', True), ('deactivate', 'staff', False), ('activate', 'staff', True),
        ):
            self.act(member, action)
            self.assertEqual((member.role, member.is_active), (role, active))
        self.assertContains(self.act(member, 'delete_everything'), 'not available')

    def test_admins_cannot_change_their_own_access(self):
        for action in ('make_staff', 'deactivate'):
            self.act(self.admin, action)
        self.assertTrue(self.admin.is_admin and self.admin.is_active)
        self.assertEqual(User.objects.count(), 1)
