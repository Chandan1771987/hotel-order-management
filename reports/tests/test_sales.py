from datetime import date, datetime, timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from orders.models import Order, Payment
from orders.tests.factories import make_item, make_order
from reports.sales import SalesReport

DAY = date(2026, 3, 10)


def at(hour, minute=0, day=DAY):
    return timezone.make_aware(datetime(day.year, day.month, day.day, hour, minute))


class SalesReportTests(TestCase):
    def setUp(self):
        self.item = make_item(price='60.50')
        self.report = SalesReport(DAY, DAY)

    def test_totals_skip_cancelled_orders_and_split_paid_from_unpaid(self):
        make_order(self.item, quantity=2, created_at=at(9), paid=True)
        make_order(self.item, quantity=1, created_at=at(10))
        make_order(self.item, quantity=5, created_at=at(11)).move_to(Order.Status.CANCELLED)
        summary = self.report.summary
        self.assertEqual((summary.orders, summary.items), (2, 3))
        self.assertEqual((summary.sales, summary.collected), (Decimal('181.5'), Decimal('121')))
        self.assertEqual((summary.outstanding, summary.average_order), (Decimal('60.5'), Decimal('90.75')))

    def test_a_duplicate_payment_does_not_double_the_sale(self):
        order = make_order(self.item, created_at=at(9), paid=True)
        Payment.objects.create(order=order, status='paid')
        self.assertEqual(self.report.summary.collected, Decimal('60.5'))

    def test_days_follow_the_hotel_time_zone(self):
        make_order(self.item, created_at=at(0))
        make_order(self.item, created_at=at(23, 59))
        self.assertEqual(self.report.summary.orders, 2)
        self.assertEqual(self.report.previous.summary.orders, 0)
        self.assertEqual(SalesReport(DAY + timedelta(days=1), DAY + timedelta(days=1)).summary.orders, 0)

    def test_previous_covers_the_same_number_of_days(self):
        previous = SalesReport(DAY, DAY + timedelta(days=6)).previous
        self.assertEqual((previous.start, previous.end), (DAY - timedelta(days=7), DAY - timedelta(days=1)))

    def test_breakdowns(self):
        thali = make_item(name='Thali', price=150, category='Lunch')
        make_order(thali, order_type='online', created_at=at(13))
        make_order(thali, created_at=at(13))
        orphan = make_order(self.item, created_at=at(9))
        Order.objects.filter(pk=orphan.pk).update(menu_item=None, order_type='')
        self.assertEqual({hour: row.orders for hour, row in self.report.by_hour() if row.orders}, {9: 1, 13: 2})
        self.assertEqual([(name, row.sales) for name, row in self.report.by_category()], [('Lunch', 300), ('Removed items', Decimal('60.5'))])
        self.assertEqual([name for name, _row in self.report.by_order_type()], ['In person', 'Online', 'Not recorded'])
