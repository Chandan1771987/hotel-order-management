from datetime import date, timedelta

from django.utils import timezone
from django.utils.translation import gettext as _

from .sales import SalesReport

DEFAULT_DAYS = 30
MAX_DAYS = 366


def parse_date(value):
    try:
        return date.fromisoformat(value or '')
    except ValueError:
        return None


def report_from(request):
    end = parse_date(request.GET.get('to')) or timezone.localdate()
    if end.year < 1900 or end.year > 9000:
        end = timezone.localdate()
    start = parse_date(request.GET.get('from')) or end - timedelta(days=DEFAULT_DAYS - 1)
    if start.year < 1900 or start.year > 9000:
        start = end - timedelta(days=DEFAULT_DAYS - 1)
    start, end = min(start, end), max(start, end)
    return SalesReport(max(start, end - timedelta(days=MAX_DAYS - 1)), end)


def quick_ranges():
    today = timezone.localdate()
    month_start = today.replace(day=1)
    last_month_end = month_start - timedelta(days=1)
    return [
        (_('Last 7 days'), today - timedelta(days=6), today),
        (_('Last 30 days'), today - timedelta(days=29), today),
        (_('This month'), month_start, today),
        (_('Last month'), last_month_end.replace(day=1), last_month_end),
    ]
