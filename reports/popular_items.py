from dataclasses import dataclass
from decimal import Decimal
from functools import cached_property

from django.db.models import Count, DecimalField, F, Sum
from django.utils import timezone

from orders.models import MenuItem
from orders.templatetags.hotel import percent_change

MIN_SALES_FOR_TREND = 5
TREND_PERCENT = 25


@dataclass
class Row:
    item: MenuItem
    orders: int
    quantity: int
    sales: Decimal
    previous_quantity: int

    @property
    def change(self):
        return percent_change(self.quantity, self.previous_quantity)

    @property
    def change_text(self):
        if not self.previous_quantity:
            return 'New sales' if self.quantity else '–'
        if self.change == 0:
            return 'Same'
        return f'{"▲" if self.change > 0 else "▼"} {abs(self.change)}%'

    @property
    def trend(self):
        if max(self.quantity, self.previous_quantity) < MIN_SALES_FOR_TREND:
            return None
        if self.change is None or self.change >= TREND_PERCENT:
            return 'growing'
        return 'slipping' if self.change <= -TREND_PERCENT else None


class PopularItemsReport:
    def __init__(self, sales_report):
        self.report = sales_report

    @cached_property
    def rows(self):
        current = self._totals(self.report)
        previous = self._totals(self.report.previous)
        nothing = (0, 0, Decimal(0))
        rows = [
            Row(item, *current.get(item.pk, nothing), previous.get(item.pk, nothing)[1])
            for item in MenuItem.objects.all()
        ]
        return sorted(rows, key=lambda row: (-row.quantity, -row.sales, row.item.name))

    @property
    def sold(self):
        return [row for row in self.rows if row.quantity > 0]

    @property
    def growing(self):
        return [row for row in self.rows if row.trend == 'growing']

    @property
    def slipping(self):
        return [row for row in self.rows if row.trend == 'slipping']

    @property
    def not_selling(self):
        return [
            row for row in self.rows
            if not row.quantity and row.item.available
            and timezone.localdate(row.item.created_at) <= self.report.start
        ]

    @property
    def growing_but_unavailable(self):
        return [row for row in self.growing if not row.item.available]

    @staticmethod
    def _totals(report):
        amount = Sum(F('quantity') * F('unit_price'), output_field=DecimalField(max_digits=20, decimal_places=2))
        rows = report.orders().order_by().values_list('menu_item').annotate(
            order_count=Count('pk'), sold=Sum('quantity'), amount=amount,
        )
        return {item_id: totals for item_id, *totals in rows}
