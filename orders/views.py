from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import ProtectedError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.text import capfirst
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST
from django.views.static import serve

from .forms import CustomerForm, DeliveryForm, MenuItemForm, OrderEditForm, OrderForm, PaymentForm
from .models import Customer, Delivery, MenuItem, Order, Payment

MAX_PER_PAGE = 100


def paginate(request, queryset):
    try:
        per_page = int(request.GET.get('per_page', 10))
    except ValueError:
        per_page = 10
    if per_page <= 0:
        per_page = 10
    return Paginator(queryset, min(per_page, MAX_PER_PAGE)).get_page(request.GET.get('page'))


def save_form(request, form_class, title, url_name, instance=None):
    form = form_class(request.POST or None, request.FILES or None, instance=instance)
    if form.is_valid():
        return redirect(url_name, form.save().pk)
    context = {'form': form, 'title': title, 'categories': MenuItem.categories()}
    return render(request, 'form.html', context)


def delete_and_return(request, record, list_url):
    label = f'{capfirst(record._meta.verbose_name)} {record.pk}'
    try:
        record.delete()
        messages.success(request, _('%(record)s was deleted.') % {'record': label})
    except ProtectedError:
        messages.error(request, _("%(record)s can't be deleted because it has orders.") % {'record': label})
    return redirect(list_url)


def menu_list(request):
    items = MenuItem.objects.all()
    if name := request.GET.get('name'):
        items = items.filter(name__icontains=name)
    if category := request.GET.get('category'):
        items = items.filter(category=category)
    context = {'page': paginate(request, items), 'categories': MenuItem.categories()}
    return render(request, 'menu/list.html', context)


def menu_json(request):
    items = MenuItem.objects.filter(available=True, name__icontains=request.GET.get('name', ''))
    page = paginate(request, items)
    return JsonResponse({
        'result': True,
        'items': [{'id': item.pk, 'text': item.name} for item in page],
        'more': page.has_next(),
        'count': page.paginator.count,
    })


def menu_detail(request, pk):
    return render(request, 'menu/detail.html', {'item': get_object_or_404(MenuItem, pk=pk)})


def menu_new(request):
    return save_form(request, MenuItemForm, _('New menu item'), 'menu_detail')


def menu_edit(request, pk):
    return save_form(request, MenuItemForm, _('Edit menu item'), 'menu_detail', get_object_or_404(MenuItem, pk=pk))


@require_POST
def menu_delete(request, pk):
    return delete_and_return(request, get_object_or_404(MenuItem, pk=pk), 'menu_list')


def customer_list(request):
    return render(request, 'customers/list.html', {'page': paginate(request, Customer.objects.all())})


def customer_detail(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    details = [(capfirst(Customer._meta.get_field(name).verbose_name), getattr(customer, name)) for name in Customer.DETAILS]
    return render(request, 'customers/detail.html', {'customer': customer, 'details': details})


def customer_new(request):
    return save_form(request, CustomerForm, _('New customer'), 'customer_detail')


def customer_edit(request, pk):
    return save_form(request, CustomerForm, _('Edit customer'), 'customer_detail', get_object_or_404(Customer, pk=pk))


@require_POST
def customer_delete(request, pk):
    return delete_and_return(request, get_object_or_404(Customer, pk=pk), 'customer_list')


def order_list(request):
    orders = Order.objects.select_related('menu_item').prefetch_related('payments', 'deliveries')
    if status := request.GET.get('status'):
        orders = orders.filter(status=status)
    context = {'page': paginate(request, orders), 'statuses': Order.Status.choices}
    return render(request, 'orders/list.html', context)


def order_detail(request, pk):
    order = get_object_or_404(Order.objects.select_related('menu_item', 'customer'), pk=pk)
    return render(request, 'orders/detail.html', {'order': order})


def order_new(request):
    order_form = OrderForm(request.POST or None)
    customer_form = CustomerForm(request.POST or None)
    if order_form.is_valid() and customer_form.is_valid():
        order = Order.place(order_form.save(commit=False), customer_form.save(commit=False))
        return redirect('order_detail', order.pk)
    return render(request, 'orders/new.html', {'order_form': order_form, 'customer_form': customer_form})


def order_edit(request, pk):
    return save_form(request, OrderEditForm, _('Edit order'), 'order_detail', get_object_or_404(Order, pk=pk))


@require_POST
def order_delete(request, pk):
    return delete_and_return(request, get_object_or_404(Order, pk=pk), 'order_list')


@require_POST
def order_status(request, pk):
    order = get_object_or_404(Order, pk=pk)
    moved = order.move_to(request.POST.get('status'))
    details = {'number': order.pk, 'status': order.get_status_display()}
    if moved:
        messages.success(request, _('Order %(number)s is now: %(status)s.') % details)
    else:
        messages.error(request, _("Order %(number)s is: %(status)s. It can't be changed to that status.") % details)
    back = request.META.get('HTTP_REFERER', '')
    if not url_has_allowed_host_and_scheme(back, {request.get_host()}, request.is_secure()):
        back = reverse('order_list')
    return redirect(back)


def payment_list(request):
    return render(request, 'orders/payments.html', {'page': paginate(request, Payment.objects.all())})


def payment_detail(request, pk):
    return render(request, 'orders/payment.html', {'payment': get_object_or_404(Payment, pk=pk)})


def payment_new(request):
    return save_form(request, PaymentForm, _('New payment'), 'payment_detail')


def payment_edit(request, pk):
    return save_form(request, PaymentForm, _('Edit payment'), 'payment_detail', get_object_or_404(Payment, pk=pk))


@require_POST
def payment_delete(request, pk):
    return delete_and_return(request, get_object_or_404(Payment, pk=pk), 'payment_list')


def delivery_list(request):
    return render(request, 'orders/deliveries.html', {'page': paginate(request, Delivery.objects.all())})


def delivery_detail(request, pk):
    return render(request, 'orders/delivery.html', {'delivery': get_object_or_404(Delivery, pk=pk)})


def delivery_new(request):
    return save_form(request, DeliveryForm, _('New delivery'), 'delivery_detail')


def delivery_edit(request, pk):
    return save_form(request, DeliveryForm, _('Edit delivery'), 'delivery_detail', get_object_or_404(Delivery, pk=pk))


@require_POST
def delivery_delete(request, pk):
    return delete_and_return(request, get_object_or_404(Delivery, pk=pk), 'delivery_list')


def photo(request, path):
    """Menu photos kept on this server. Photos kept in S3 have their own address and never come here."""
    return serve(request, path, document_root=settings.MEDIA_ROOT)
