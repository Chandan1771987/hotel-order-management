from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from decimal import Decimal
from functools import cached_property
from itertools import groupby

from django.db.models import Exists, OuterRef
from django.utils import timezone

from orders.models import Order, Payment


@dataclass
class Sale:
    placed_at: datetime
    quantity: int
    unit_price: Decimal
    order_type: str
    category: str
    paid: bool

    @property
    def amount(self):
        return self.unit_price * self.quantity


@dataclass
class Summary:
    sales_list: list = field(repr=False)

    def __post_init__(self):
        self.orders = len(self.sales_list)
        self.items = sum(sale.quantity for sale in self.sales_list)
        self.sales = sum((sale.amount for sale in self.sales_list), Decimal(0))
        self.collected = sum((sale.amount for sale in self.sales_list if sale.paid), Decimal(0))
        self.outstanding = self.sales - self.collected
        self.average_order = self.sales / self.orders if self.orders else Decimal(0)


class SalesReport:
    def __init__(self, start, end):
        self.start = start
        self.end = end

    @property
    def days(self):
        return (self.end - self.start).days + 1

    @cached_property
    def previous(self):
        return SalesReport(self.start - timedelta(days=self.days), self.start - timedelta(days=1))

    def orders(self):
        return Order.objects.exclude(status=Order.Status.CANCELLED).filter(
            created_at__gte=self._midnight(self.start),
            created_at__lt=self._midnight(self.end + timedelta(days=1)),
        )

    @cached_property
    def summary(self):
        return Summary(self._sales)

    def daily(self):
        by_date = self._group(lambda sale: sale.placed_at.date())
        dates = (self.start + timedelta(days=offset) for offset in range(self.days))
        return [(date, Summary(by_date.get(date, []))) for date in dates]

    def by_hour(self):
        by_hour = self._group(lambda sale: sale.placed_at.hour)
        return [(hour, Summary(by_hour.get(hour, []))) for hour in range(24)]

    def by_category(self):
        return self._breakdown(lambda sale: sale.category or 'Removed items')

    def by_order_type(self):
        labels = dict(Order.Type.choices)
        return self._breakdown(lambda sale: labels.get(sale.order_type, sale.order_type) or 'Not recorded')

    @cached_property
    def _sales(self):
        paid = Payment.objects.filter(order=OuterRef('pk'), status=Payment.Status.PAID)
        rows = self.orders().order_by().values_list(
            'created_at', 'quantity', 'unit_price', 'order_type', 'menu_item__category', Exists(paid),
        )
        return [Sale(timezone.localtime(placed_at), *row) for placed_at, *row in rows]

    def _group(self, key):
        return {name: list(sales) for name, sales in groupby(sorted(self._sales, key=key), key)}

    def _breakdown(self, key):
        rows = [(name, Summary(sales)) for name, sales in self._group(key).items()]
        return sorted(rows, key=lambda row: (-row[1].sales, row[0]))

    @staticmethod
    def _midnight(date):
        return timezone.make_aware(datetime.combine(date, time.min))
