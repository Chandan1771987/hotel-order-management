import os
import random
import secrets
from datetime import datetime, time, timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from hotels.models import Hotel
from orders.models import Customer, Delivery, MenuItem, Order, Payment

MENU = [
    ('Masala Dosa', 70, 'Breakfast', 9), ('Idli Sambar', 40, 'Breakfast', 7), ('Poori Bhaji', 60, 'Breakfast', 3),
    ('Veg Thali', 150, 'Lunch', 6), ('Chicken Biryani', 220, 'Lunch', 8), ('Curd Rice', 80, 'Lunch', 2),
    ('Paneer Butter Masala', 210, 'Dinner', 5), ('Butter Naan', 35, 'Dinner', 7), ('Fish Curry', 260, 'Dinner', 0),
    ('Filter Coffee', 25, 'Drinks', 9), ('Fresh Lime Soda', 45, 'Drinks', 3),
]
HOURS = {'Breakfast': (7, 11), 'Lunch': (12, 15), 'Dinner': (19, 22), 'Drinks': (8, 21)}
NAMES = ['Asha', 'Ravi', 'Meena', 'Kiran', 'Divya', 'Arjun']
DAYS = 60


class Command(BaseCommand):
    help = 'Add a demo admin, menu and 60 days of orders (development only)'

    @transaction.atomic
    def handle(self, *args, **options):
        if not (settings.DEBUG or settings.TESTING):
            raise CommandError('Demo data is only for development. Set DJANGO_DEBUG=1.')
        self.add_admin()
        with timezone.override(self.add_hotel().zone):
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
        menu = [(MenuItem.objects.create(name=name, price=price, category=category), weight) for name, price, category, weight in MENU]
        MenuItem.objects.update(created_at=now - timedelta(days=90))
        for days_ago in reversed(range(DAYS)):
            date = timezone.localdate() - timedelta(days=days_ago)
            for item, weight in menu:
                if days_ago < DAYS // 2:
                    weight = {'Chicken Biryani': weight * 2, 'Poori Bhaji': weight // 3}.get(item.name, weight)
                for _ in range((rng.randint(0, weight) + 1) // 2):
                    placed_at = timezone.make_aware(
                        datetime.combine(date, time(rng.randint(*HOURS[item.category]), rng.randrange(60)))
                    )
                    if placed_at <= now:
                        self.add_order(rng, item, placed_at, now)

    def add_order(self, rng, item, placed_at, now):
        order = Order.place(
            Order(menu_item=item, quantity=rng.randint(1, 3), order_type=rng.choice(Order.Type.values)),
            Customer(name=rng.choice(NAMES)),
        )
        if now - placed_at < timedelta(hours=2):
            status = rng.choice(Order.OPEN_STATUSES)
        else:
            status = Order.Status.CANCELLED if rng.random() < 0.04 else Order.Status.COMPLETED
        Order.objects.filter(pk=order.pk).update(created_at=placed_at, status=status)
        if status == Order.Status.COMPLETED:
            order.deliveries.update(status=Delivery.Status.DELIVERED)
            if rng.random() < 0.93:
                order.payments.update(status=Payment.Status.PAID)
