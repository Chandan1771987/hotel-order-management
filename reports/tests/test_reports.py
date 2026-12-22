import csv
import io
import json
from datetime import date, datetime, timedelta

from django.test import TestCase
from django.utils import timezone

from orders.models import Order
from orders.tests.factories import make_item, make_order, make_user
from orders.templatetags.hotel import percent_change, rupees, share_of
from reports.popular_items import PopularItemsReport
from reports.sales import SalesReport


def local(*parts):
    return timezone.make_aware(datetime(*parts))


class ReportPageTests(TestCase):
    PAGES = ('/admin/earnings', '/admin/earnings.csv', '/admin/analytics', '/admin/popular_items')

    def setUp(self):
        self.client.force_login(make_user(role='admin'))

    def test_only_admins(self):
        self.client.force_login(make_user())
        for path in self.PAGES:
            self.assertRedirects(self.client.get(path), '/')

    def test_earnings_and_csv(self):
        make_order(quantity=2, paid=True, created_at=local(2026, 3, 10, 9))
        make_order(quantity=1, created_at=local(2026, 3, 12, 9))
        query = '?from=2026-03-10&to=2026-03-12'
        self.assertEqual([day.orders for _, day in self.client.get(f'/admin/earnings{query}').context['days']], [1, 0, 1])
        rows = list(csv.reader(io.StringIO(self.client.get(f'/admin/earnings.csv{query}').content.decode())))
        self.assertEqual(rows[1:], [
            ['2026-03-10', '1', '2', '120.00', '120.00', '0.00'],
            ['2026-03-11', '0', '0', '0.00', '0.00', '0.00'],
            ['2026-03-12', '1', '1', '60.00', '0.00', '60.00'],
        ])

    def test_odd_date_ranges(self):
        for query, days in {
            '': 30, '?from=nope&to=': 30, '?from=2026-03-12&to=2026-03-10': 3,
            '?from=1900-01-01&to=2026-03-10': 366, '?to=0001-01-01': 30, '?to=9999-12-31': 30, '?from=0001-01-01': 30,
        }.items():
            for page in self.PAGES:
                self.assertEqual(self.client.get(page + query).status_code, 200, page + query)
            self.assertEqual(len(self.client.get(f'/admin/earnings{query}').context['days']), days, query)

    def test_analytics(self):
        make_order(quantity=2, created_at=local(2026, 3, 10, 13))
        response = self.client.get('/admin/analytics?from=2026-03-09&to=2026-03-10')
        spec = json.loads(response.context['day_chart']['spec'])
        self.assertEqual((spec['labels'], spec['values']), (['9 Mar', '10 Mar'], [0, 120]))
        self.assertEqual(response.context['busiest_hour'][0], '1 PM')
        self.assertContains(response, 'data-chart=', count=3)

    def test_a_menu_name_cannot_inject_html(self):
        make_order(make_item(name='"><script>alert(1)</script>'))
        self.assertNotContains(self.client.get('/admin/popular_items'), '<script>alert(1)')

    def test_empty_reports(self):
        for path in ('/admin/analytics', '/admin/popular_items'):
            response = self.client.get(path)
            self.assertContains(response, 'No orders in these dates.')
            self.assertNotContains(response, 'chart.js')


class PopularItemsTests(TestCase):
    START = date(2026, 3, 8)

    def setUp(self):
        self.report = PopularItemsReport(SalesReport(self.START, self.START + timedelta(days=6)))

    def item(self, name, **fields):
        return make_item(**{'name': name, 'created_at': local(2026, 1, 1), **fields})

    def sell(self, name, now=0, before=0, **fields):
        item = self.item(name, **fields)
        if now:
            make_order(item, quantity=now, created_at=local(2026, 3, 9))
        if before:
            make_order(item, quantity=before, created_at=local(2026, 3, 7))

    def names(self, rows):
        return [row.item.name for row in rows]

    def test_ranking(self):
        self.sell('Idli', now=3)
        self.sell('Dosa', now=9)
        self.sell('Vada', now=9)
        Order.objects.filter(menu_item__name='Vada').update(status='cancelled')
        self.assertEqual(self.names(self.report.sold), ['Dosa', 'Idli'])
        self.assertEqual(self.report.sold[0].sales, 540)

    def test_trends(self):
        self.sell('Dosa', now=10, before=5)
        self.sell('Thali', now=6)
        self.sell('Idli', now=4, before=10)
        self.sell('Steady', now=10, before=9)
        self.sell('Tiny', now=2, before=1)
        self.item('Vada')
        self.item('Hidden', available=False)
        self.item('Brand new', created_at=local(2026, 3, 11))
        self.assertEqual(self.names(self.report.growing), ['Dosa', 'Thali'])
        self.assertEqual(self.names(self.report.slipping), ['Idli'])
        self.assertEqual(self.names(self.report.not_selling), ['Vada'])


class FormattingTests(TestCase):
    def test_halves_round_up(self):
        self.assertEqual((percent_change(9, 8), share_of(1, 8), share_of(0, 0)), (13, '13%', '–'))
        self.assertEqual((percent_change(7, 8), percent_change(1, 0)), (-13, None))
        self.assertEqual((rupees('1234567.005'), rupees(0)), ('₹1,234,567.01', '₹0.00'))
