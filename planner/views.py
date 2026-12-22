import csv
from datetime import timedelta

from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.translation import get_language
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from hotels.models import Hotel
from orders.models import MenuItem
from reports.access import admin_required
from reports.dates import parse_date
from reports.views import chart

from .forecast import MIN_DAYS, Forecast
from .history import past_days, public_holidays

DAYS_AHEAD = 7
AIMS = {
    'waste': (0.5, gettext_lazy('Waste less')),
    'balanced': (0.75, gettext_lazy('Balanced')),
    'plenty': (0.9, gettext_lazy('Avoid running out')),
}


def build_plan(request):
    today = timezone.localdate()
    date = parse_date(request.GET.get('date'))
    if date is None or not today <= date <= today + timedelta(days=DAYS_AHEAD):
        date = today + timedelta(days=1)
    aim = request.GET.get('aim')
    if aim not in AIMS:
        aim = 'balanced'

    names = public_holidays(Hotel.current().country, range(today.year - 1, today.year + 2), get_language())
    forecast = Forecast(past_days(today, names), AIMS[aim][0])
    items = MenuItem.objects.filter(available=True)
    holiday = names.get(date, '')
    plans = [forecast.plan(item.pk, date, holiday) for item in items if forecast.is_ready(item.pk)]
    review = forecast.review
    by_id = {item.pk: item for item in items}
    return {
        'date': date,
        'dates': [today + timedelta(days=offset) for offset in range(DAYS_AHEAD + 1)],
        'aim': aim,
        'aims': [(key, label) for key, (_share, label) in AIMS.items()],
        'holiday': holiday,
        'uplift': forecast.uplift - 1,
        'closed': forecast.usually_closed(date, holiday),
        'rows': sorted(((by_id[plan.dish], plan) for plan in plans), key=lambda row: (-row[1].prepare, row[0].name)),
        'too_new': [item for item in items if not forecast.is_ready(item.pk)],
        'min_days': MIN_DAYS,
        'review': review,
        'copy_off_by': review.off_by('last_week'),
    }


@admin_required
def planner(request):
    plan = build_plan(request)
    days = plan['review'].by_day()
    if days:
        plan['chart'] = chart(
            _('Planned and actual sales'), [date_format(date, 'j M') for date, _expected, _sold in days], kind='line',
            series=[
                (_('Sold'), [sold for _date, _expected, sold in days]),
                (_('Planned'), [round(expected, 1) for _date, expected, _sold in days]),
            ],
        )
    return render(request, 'planner/planner.html', plan)


@admin_required
def planner_csv(request):
    plan = build_plan(request)
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="prep-plan-{plan["date"]}.csv"'
    writer = csv.writer(response)
    writer.writerow([_('Dish'), _('Category'), _('Prepare'), _('Expected'), _('Low'), _('High')])
    for item, row in plan['rows']:
        writer.writerow([csv_safe(item.name), csv_safe(item.category), row.prepare, round(row.expected, 1), row.low, row.high])
    return response


def csv_safe(text):
    """Stops a spreadsheet from running a name that looks like a formula."""
    return f"'{text}" if text[:1] in ('=', '+', '-', '@', '\t', '\r') else text
