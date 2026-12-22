from django.contrib.auth import get_user_model
from django.utils import timezone

from orders.models import Customer, MenuItem, Order


def make_user(**fields):
    fields.setdefault('email', f'user{get_user_model().objects.count()}@example.com')
    fields.setdefault('approved_at', timezone.now())
    return get_user_model().objects.create_user(password='example-pass', **fields)


def make_item(**fields):
    created_at = fields.pop('created_at', None)
    item = MenuItem.objects.create(**{'name': 'Masala Dosa', 'price': '60', **fields})
    if created_at:
        MenuItem.objects.filter(pk=item.pk).update(created_at=created_at)
    item.refresh_from_db()
    return item


def make_order(item=None, created_at=None, paid=False, **fields):
    order = Order.place(Order(menu_item=item or make_item(), **fields), Customer(name='Asha'))
    if created_at:
        Order.objects.filter(pk=order.pk).update(created_at=created_at)
    if paid:
        order.payments.update(status='paid')
    return Order.objects.get(pk=order.pk)
