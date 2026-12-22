from collections import defaultdict
from datetime import datetime, time, timedelta

import holidays
from django.utils import timezone

from orders.models import Order

from .forecast import Day

HISTORY_DAYS = 365


def public_holidays(country, years, language='en'):
    """Nationwide public holidays by date. Empty for the few places the calendar does not cover."""
    calendar = getattr(holidays, country, None)
    supported = getattr(calendar, 'supported_languages', ())
    match = next((code for code in supported if code.split('_')[0] == language), None)
    match = match or next((code for code in supported if code.startswith('en')), None)
    try:
        return dict(holidays.country_holidays(country, years=years, language=match))
    except NotImplementedError:
        return {}


def past_days(today, holiday_names):
    """One entry for every day from the first recorded order up to yesterday."""
    midnight = timezone.make_aware(datetime.combine(today, time.min))
    first = timezone.make_aware(datetime.combine(today - timedelta(days=HISTORY_DAYS), time.min))
    rows = (
        Order.objects.exclude(status=Order.Status.CANCELLED)
        .filter(created_at__gte=first, created_at__lt=midnight)
        .order_by().values_list('created_at', 'menu_item_id', 'quantity')
    )
    sold = defaultdict(lambda: defaultdict(int))
    for placed_at, item_id, quantity in rows.iterator():
        sold[timezone.localdate(placed_at)][item_id] += quantity
    if not sold:
        return []
    start = min(sold)
    dates = (start + timedelta(days=offset) for offset in range((today - start).days))
    return [Day(date, dict(sold.get(date, {})), holiday_names.get(date, '')) for date in dates]
