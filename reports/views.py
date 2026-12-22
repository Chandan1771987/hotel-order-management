from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import User
from orders.models import MenuItem, Order

from .access import admin_required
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
        messages.error(request, "You can't change your own access.")
        return redirect('staff')

    if action == 'approve':
        user.approve()
        messages.success(request, f'{user.email} can now log in.')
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
        messages.success(request, f'{user.email} was updated.')
    else:
        messages.error(request, 'That change is not available.')
    return redirect('staff')
