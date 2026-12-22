import csv
import json
from datetime import time

from babel.dates import format_time
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.translation import gettext as _
from django.utils.translation import ngettext
from django.views.decorators.http import require_POST

from accounts.models import User
from hotels.models import Hotel
from orders.models import MenuItem, Order

from .access import admin_required
from .dates import quick_ranges, report_from
from .popular_items import PopularItemsReport
from .sales import SalesReport


@admin_required
def dashboard(request):
    today = timezone.localdate()
    report = SalesReport(today, today)
    open_orders = Order.objects.filter(status__in=Order.OPEN_STATUSES)
    counts = dict(open_orders.order_by().values_list('status').annotate(Count('pk')))
    return render(request, 'reports/dashboard.html', {
        'date': today,
        'today': report.summary,
        'yesterday': report.previous.summary,
        'open_counts': [(status, status.label, counts.get(status, 0)) for status in Order.OPEN_STATUSES],
        'open_orders': open_orders.select_related('menu_item', 'customer').order_by('created_at')[:10],
        'waiting_users': User.objects.awaiting_approval().count(),
        'unavailable_items': MenuItem.objects.filter(available=False).order_by('name'),
    })


def render_report(request, template, report, **context):
    return render(request, template, {
        'report': report, 'total': report.summary, 'previous': report.previous.summary,
        'period': ngettext('previous %(days)s day', 'previous %(days)s days', report.days) % {'days': report.days},
        'quick_ranges': quick_ranges(), **context,
    })


def chart(title, labels, values=(), kind='bar', label=None, currency=False, horizontal=False, series=None):
    hotel = Hotel.current()
    series = series or [(label or _('Sales'), [float(value) for value in values])]
    spec = {
        'type': kind, 'horizontal': horizontal,
        'locale': str(hotel.locale).replace('_', '-'), 'currency': hotel.currency if currency else None,
        'labels': labels, 'series': [{'label': name, 'values': data} for name, data in series],
    }
    return {'title': title, 'height': 60 + len(labels) * 36 if horizontal else 260, 'spec': json.dumps(spec)}


@admin_required
def earnings(request):
    report = report_from(request)
    return render_report(request, 'reports/earnings.html', report, days=report.daily()[::-1])


@admin_required
def earnings_csv(request):
    report = report_from(request)
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="earnings-{report.start}-to-{report.end}.csv"'
    hotel = Hotel.current()
    writer = csv.writer(response)
    writer.writerow([_('Date'), _('Orders'), _('Items sold'), _('Sales'), _('Tax'), _('Collected'), _('Outstanding')])
    for date, day in report.daily():
        amounts = [hotel.round(amount) for amount in (day.sales, day.tax, day.collected, day.outstanding)]
        writer.writerow([date, day.orders, day.items, *amounts])
    return response


@admin_required
def analytics(request):
    report = report_from(request)
    if not report.summary.orders:
        return render_report(request, 'reports/analytics.html', report)

    locale = Hotel.current().locale
    days = report.daily()
    hours = [(format_time(time(hour), 'short', locale=locale), row) for hour, row in report.by_hour()]
    categories = report.by_category()
    return render_report(
        request, 'reports/analytics.html', report,
        best_day=max(days, key=lambda day: day[1].sales),
        busiest_hour=max(hours, key=lambda hour: hour[1].orders),
        hours=[hour for hour in hours if hour[1].orders],
        categories=categories,
        order_types=report.by_order_type(),
        day_chart=chart(
            _('Sales by day'), [date_format(date, 'j M') for date, _ in days], [day.sales for _, day in days],
            kind='line', currency=True,
        ),
        hour_chart=chart(_('Orders by hour of day'), [name for name, _ in hours], [row.orders for _, row in hours], label=_('Orders')),
        category_chart=chart(
            _('Sales by category'), [name for name, _ in categories], [row.sales for _, row in categories],
            currency=True, horizontal=True,
        ),
    )


@admin_required
def popular_items(request):
    report = report_from(request)
    popular = PopularItemsReport(report)
    sold = popular.sold
    top = sold[:10]
    return render_report(
        request, 'reports/popular_items.html', report,
        popular=popular,
        sold=sold,
        sold_total=sum(row.sales for row in sold),
        top_chart=chart(
            _('Best sellers by quantity'), [row.item.name for row in top], [row.quantity for row in top],
            label=_('Sold'), horizontal=True,
        ),
    )


@admin_required
def staff(request):
    users = sorted(User.objects.all(), key=lambda user: (user.is_approved, user.email))
    return render(request, 'reports/staff.html', {'page': Paginator(users, 25).get_page(request.GET.get('page'))})


@admin_required
@require_POST
def staff_update(request, pk):
    user = get_object_or_404(User, pk=pk)
    action = request.POST.get('action')
    if user == request.user:
        messages.error(request, _("You can't change your own access."))
        return redirect('staff')

    if action == 'approve':
        user.approve()
        messages.success(request, _('%(email)s can now log in.') % {'email': user.email})
        return redirect('staff')

    changes = {
        'make_admin': ('role', User.Role.ADMIN),
        'make_staff': ('role', User.Role.STAFF),
        'activate': ('is_active', True),
        'deactivate': ('is_active', False),
    }
    if action in changes:
        setattr(user, *changes[action])
        user.save()
        messages.success(request, _('%(email)s was updated.') % {'email': user.email})
    else:
        messages.error(request, _('That change is not available.'))
    return redirect('staff')
