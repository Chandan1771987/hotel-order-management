import os
import random
import secrets
from datetime import datetime, time, timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from accounts.models import User
from hotels.models import Hotel
from orders.models import Customer, Delivery, MenuItem, Order, Payment
from planner.history import public_holidays

MENU = [
    ('Masala Dosa', 70, 'Breakfast', 9), ('Idli Sambar', 40, 'Breakfast', 7), ('Poori Bhaji', 60, 'Breakfast', 3),
    ('Veg Thali', 150, 'Lunch', 6), ('Chicken Biryani', 220, 'Lunch', 8), ('Curd Rice', 80, 'Lunch', 2),
    ('Paneer Butter Masala', 210, 'Dinner', 5), ('Butter Naan', 35, 'Dinner', 7), ('Fish Curry', 260, 'Dinner', 0),
    ('Filter Coffee', 25, 'Drinks', 9), ('Fresh Lime Soda', 45, 'Drinks', 3),
]
HOURS = {'Breakfast': (7, 11), 'Lunch': (12, 15), 'Dinner': (19, 22), 'Drinks': (8, 21)}
NAMES = ['Asha', 'Ravi', 'Meena', 'Kiran', 'Divya', 'Arjun']
DAYS = 120
BUSY = [0.7, 0.8, 0.9, 1.0, 1.2, 1.5, 1.4]
HOLIDAY_BUSY = 1.4


class Command(BaseCommand):
    help = 'Add a demo admin, menu and four months of orders (development only)'

    @transaction.atomic
    def handle(self, *args, **options):
        if not (settings.DEBUG or settings.TESTING):
            raise CommandError('Demo data is only for development. Set DJANGO_DEBUG=1.')
        self.add_admin()
        with self.add_hotel().in_use():
            self.add_sales()

    def add_sales(self):
        if Order.objects.exists() or MenuItem.objects.exists():
            self.stdout.write('There is already a menu or orders, so no demo orders were added.')
            return
        self.add_orders(random.Random(2020))
        self.stdout.write(f'Added {MenuItem.objects.count()} menu items and {Order.objects.count()} orders.')

    def add_admin(self):
        email = os.environ.get('ADMIN_EMAIL', 'admin@example.com').strip().lower()
        if User.objects.filter(email=email).exists():
            return
        password = os.environ.get('ADMIN_PASSWORD')
        if not password:
            password = secrets.token_urlsafe(12)
            self.stdout.write(f'Password for {email}: {password}')
        User.objects.create_user(email, password, role=User.Role.ADMIN, approved_at=timezone.now())

    def add_hotel(self):
        hotel = Hotel.load()
        if hotel.pk is None:
            hotel = Hotel(name='Demo Hotel', country='IN', currency='INR', time_zone='Asia/Kolkata')
            hotel.save()
        return hotel

    def add_orders(self, rng):
        now = timezone.now()
        today = timezone.localdate()
        holidays = public_holidays(Hotel.current().country, (today.year - 1, today.year))
        menu = [(MenuItem.objects.create(name=name, price=price, category=category), weight) for name, price, category, weight in MENU]
        MenuItem.objects.update(created_at=now - timedelta(days=DAYS + 30))

        placed = []
        for days_ago in reversed(range(DAYS)):
            date = today - timedelta(days=days_ago)
            chance = 0.17 * BUSY[date.weekday()] * (HOLIDAY_BUSY if date in holidays else 1)
            for item, weight in menu:
                if days_ago < 30:
                    weight = {'Chicken Biryani': weight * 2, 'Poori Bhaji': 1}.get(item.name, weight)
                for _ in range(sum(rng.random() < chance for _ in range(weight * 2))):
                    placed_at = timezone.make_aware(
                        datetime.combine(date, time(rng.randint(*HOURS[item.category]), rng.randrange(60)))
                    )
                    if placed_at <= now:
                        placed.append((placed_at, item))
        self.save_orders(rng, sorted(placed, key=lambda row: row[0]), now)

    def save_orders(self, rng, placed, now):
        first_customer = (Customer.objects.aggregate(last=Max('pk'))['last'] or 0) + 1
        customers, orders, payments, deliveries = [], [], [], []
        for number, (placed_at, item) in enumerate(placed):
            customers.append(Customer(pk=first_customer + number, name=rng.choice(NAMES)))
            order = Order(
                pk=number + 1, menu_item=item, customer=customers[-1], quantity=rng.randint(1, 3),
                order_type=rng.choice(Order.Type.values),
            )
            order.take_price()
            order.work_out_total()
            if now - placed_at < timedelta(hours=2):
                order.status = rng.choice(Order.OPEN_STATUSES)
            else:
                order.status = Order.Status.CANCELLED if rng.random() < 0.04 else Order.Status.COMPLETED
            done = order.status == Order.Status.COMPLETED
            paid = done and rng.random() < 0.93
            orders.append(order)
            payments.append(Payment(
                order=order, payment_type=order.order_type, status=Payment.Status.PAID if paid else Payment.Status.PENDING,
            ))
            deliveries.append(Delivery(order=order, status=Delivery.Status.DELIVERED if done else Delivery.Status.PENDING))

        for records in (customers, orders, payments, deliveries):
            type(records[0]).objects.bulk_create(records, batch_size=500)
        for order, (placed_at, _item) in zip(orders, placed, strict=True):
            order.created_at = placed_at
        Order.objects.bulk_update(orders, ['created_at'], batch_size=300)
