import csv
import io
import json
from datetime import date, datetime, timedelta
from unittest import mock
from zoneinfo import ZoneInfo

from django.test import TestCase
from django.utils import timezone

from hotels.tests.factories import make_hotel
from orders.models import Order
from orders.tests.factories import make_item, make_order, make_user
from planner.history import past_days, public_holidays

NOW = datetime(2026, 12, 22, 10, tzinfo=ZoneInfo('Europe/Paris'))


class PlannerPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        make_hotel(country='FR', currency='EUR', time_zone='Europe/Paris')
        cls.admin = make_user(role='admin')
        cls.dish = make_item(name='=Galette')
        cls.new_dish = make_item(name='Bisque')
        for days_ago in range(1, 41):
            make_order(cls.dish, quantity=4, created_at=NOW - timedelta(days=days_ago))
        make_order(cls.new_dish, created_at=NOW - timedelta(days=2))
        make_order(cls.dish, quantity=99, created_at=NOW)

    def setUp(self):
        self.client.force_login(self.admin)
        patcher = mock.patch('django.utils.timezone.now', return_value=NOW)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_only_admins(self):
        self.client.force_login(make_user())
        for path in ('/admin/planner', '/admin/planner.csv'):
            self.assertRedirects(self.client.get(path), '/')

    def test_the_plan(self):
        response = self.client.get('/admin/planner')
        self.assertEqual(response.context['date'], date(2026, 12, 23))
        (item, plan), = response.context['rows']
        self.assertEqual((item, plan.prepare, plan.low, plan.high), (self.dish, 4, 4, 4))
        self.assertContains(response, 'Too new to plan: Bisque')
        self.assertContains(response, 'Would have run out')
        spec = json.loads(response.context['chart']['spec'])
        self.assertEqual([series['label'] for series in spec['series']], ['Sold', 'Planned'])

    def test_public_holidays_follow_the_country(self):
        self.assertContains(self.client.get('/admin/planner?date=2026-12-25'), 'Public holiday: Christmas Day.')
        make_hotel(country='JP', currency='EUR', time_zone='Europe/Paris')
        self.assertNotContains(self.client.get('/admin/planner?date=2026-12-25'), 'Public holiday')

    def test_odd_choices_fall_back(self):
        for query in ('?date=2027-05-01', '?date=nope', '?date=2026-12-01', '?aim=everything'):
            response = self.client.get(f'/admin/planner{query}')
            self.assertEqual((response.context['date'], response.context['aim']), (date(2026, 12, 23), 'balanced'))

    def test_csv(self):
        rows = list(csv.reader(io.StringIO(self.client.get('/admin/planner.csv').content.decode())))
        self.assertEqual(rows[1:], [["'=Galette", 'Uncategorised', '4', '4.0', '4', '4']])

    def test_too_little_history(self):
        Order.objects.filter(created_at__lt=NOW - timedelta(days=5)).delete()
        self.assertContains(self.client.get('/admin/planner'), 'needs 14 days of sales')
        Order.objects.all().delete()
        self.assertContains(self.client.get('/admin/planner'), 'needs 14 days of sales')


class HistoryTests(TestCase):
    def test_days_use_local_dates_and_skip_cancelled_orders(self):
        item = make_item()
        zone = ZoneInfo('Asia/Tokyo')
        with timezone.override(zone):
            make_order(item, quantity=2, created_at=datetime(2026, 3, 10, 0, 30, tzinfo=zone))
            make_order(item, quantity=5, created_at=datetime(2026, 3, 11, 9, tzinfo=zone)).move_to('cancelled')
            make_order(item, quantity=3, created_at=datetime(2026, 3, 12, 23, 30, tzinfo=zone))
            days = past_days(date(2026, 3, 13), {date(2026, 3, 11): 'Festival'})
        self.assertEqual([(day.date.day, day.sold.get(item.pk), day.holiday) for day in days], [(10, 2, ''), (11, None, 'Festival'), (12, 3, '')])

    def test_holiday_calendars(self):
        for country, day in (('IN', date(2026, 8, 15)), ('US', date(2026, 7, 4)), ('BR', date(2026, 9, 7)), ('JP', date(2026, 1, 1))):
            self.assertIn(day, public_holidays(country, [2026]), country)
        self.assertEqual(public_holidays('ZZ', [2026]), {})
