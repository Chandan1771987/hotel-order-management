from datetime import datetime, timezone as zones
from decimal import Decimal
from importlib import import_module
from unittest import mock
from zoneinfo import ZoneInfo

from babel.numbers import get_currency_precision
from django.apps import apps
from django.test import TestCase, override_settings

from accounts.models import User
from hotels.forms import setup_code
from hotels.models import Hotel
from hotels.places import countries, currency_choices, time_zone_choices
from orders.models import MenuItem
from orders.tests.factories import make_item, make_order, make_user

from .factories import make_hotel

JAPAN = {
    'name': 'Sakura', 'country': 'JP', 'currency': 'JPY', 'time_zone': 'Asia/Tokyo', 'language': 'en',
    'tax_name': 'Tax', 'tax_rate': '10', 'prices_include_tax': 'on',
}
ADMIN = {'email': 'owner@example.com', 'password1': 'example-pass', 'password2': 'example-pass'}


class PlacesTests(TestCase):
    def test_every_country_suggests_settings_the_form_accepts(self):
        currencies, zones = dict(currency_choices()), dict(time_zone_choices())
        self.assertGreater(len(countries()), 200)
        for code, country in countries().items():
            self.assertIn(country['currency'], currencies, code)
            self.assertIn(country['zone'], country['zones'], code)
            self.assertIn(country['zone'], zones, code)
            ZoneInfo(country['zone'])

    def test_money_follows_the_currency_and_country(self):
        for country, currency, amount, text in (
            ('IN', 'INR', '102870', '₹1,02,870.00'), ('US', 'USD', '1234.565', '$1,234.57'),
            ('JP', 'JPY', '1234.5', '¥1,235'), ('KW', 'KWD', '1.2345', 'KWD1.235'), ('GB', 'GBP', '0', '£0.00'),
        ):
            self.assertEqual(Hotel(country=country, currency=currency).money(Decimal(amount)), text)

    def test_every_country_can_show_money(self):
        for code, country in countries().items():
            hotel = Hotel(country=code, currency=country['currency'])
            self.assertTrue(hotel.money(Decimal('1234.5')), code)
            self.assertLessEqual(get_currency_precision(hotel.currency), 3, code)


class SetupTests(TestCase):
    def test_a_new_installation_starts_with_setup(self):
        for path in ('/users/sign_in', '/users/sign_up'):
            self.assertRedirects(self.client.get(path), '/setup')

    @override_settings(DEBUG=True)
    def test_setup_creates_the_hotel_and_logs_the_admin_in(self):
        response = self.client.post('/setup', {**JAPAN, **ADMIN}, follow=True)
        self.assertContains(response, 'Your hotel is ready')
        self.assertContains(response, 'Sakura')
        admin = User.objects.get()
        self.assertTrue(admin.is_admin and admin.can_log_in)
        self.assertEqual(Hotel.load().currency, 'JPY')
        self.client.logout()
        self.assertRedirects(self.client.get('/setup'), '/', fetch_redirect_response=False)
        self.client.post('/setup', {**JAPAN, **ADMIN, 'email': 'other@example.com'})
        self.assertEqual(User.objects.count(), 1)

    def test_production_needs_the_code_from_the_log(self):
        with self.assertLogs('hotels.views', 'WARNING') as logs:
            response = self.client.post('/setup', {**JAPAN, **ADMIN, 'code': 'guess'})
        self.assertContains(response, 'not the setup code')
        self.assertNotContains(response, setup_code())
        self.assertIn(setup_code(), logs.output[0])
        self.assertFalse(User.objects.exists() or Hotel.objects.exists())
        with self.assertLogs('hotels.views', 'WARNING'):
            self.client.post('/setup', {**JAPAN, **ADMIN, 'code': f' {setup_code()} '})
        self.assertTrue(User.objects.exists() and Hotel.objects.exists())

    @override_settings(DEBUG=True)
    def test_mistakes_save_nothing(self):
        for changes in ({'country': 'XX'}, {'currency': 'ZZZ'}, {'time_zone': 'Mars/Base'}, {'tax_rate': '101'}, {'password2': 'no'}):
            self.assertContains(self.client.post('/setup', {**JAPAN, **ADMIN, **changes}), 'pointing label')
        self.assertFalse(User.objects.exists() or Hotel.objects.exists())


class SettingsTests(TestCase):
    def setUp(self):
        make_hotel()
        self.client.force_login(make_user(role='admin'))

    def test_only_admins(self):
        self.client.force_login(make_user())
        self.client.post('/admin/settings', JAPAN)
        self.assertEqual(Hotel.load().currency, 'USD')

    def test_changing_the_settings(self):
        response = self.client.post('/admin/settings', JAPAN, follow=True)
        self.assertContains(response, 'settings were saved')
        self.assertEqual(Hotel.load().name, 'Sakura')

    def test_the_currency_is_fixed_once_there_are_orders(self):
        make_order()
        self.assertContains(self.client.post('/admin/settings', JAPAN), 'once orders have been taken')
        self.client.post('/admin/settings', {**JAPAN, 'currency': 'USD'})
        self.assertEqual((Hotel.load().currency, Hotel.load().country), ('USD', 'JP'))

    def test_prices_follow_the_currency(self):
        make_hotel(currency='JPY', country='JP')
        self.assertContains(self.client.post('/menu_items/new', {'name': 'Ramen', 'price': '900.5'}), 'at most 0 decimal places')
        self.assertContains(self.client.get('/menu_items/new'), 'step="1" min="0"')
        self.client.post('/menu_items/new', {'name': 'Ramen', 'price': '900'})
        item = MenuItem.objects.get()
        self.assertContains(self.client.get(f'/menu_items/{item.pk}'), '¥900<')
        self.assertContains(self.client.get(f'/menu_items/{item.pk}/edit'), 'value="900"')

    def test_today_follows_the_hotel_time_zone(self):
        make_order(make_item(), created_at=datetime(2026, 3, 10, 20, tzinfo=zones.utc))
        now = datetime(2026, 3, 10, 21, tzinfo=zones.utc)
        for zone, orders in (('UTC', 1), ('Asia/Tokyo', 1), ('Pacific/Kiritimati', 1), ('America/New_York', 1)):
            make_hotel(time_zone=zone)
            with mock.patch('django.utils.timezone.now', return_value=now):
                response = self.client.get('/admin')
            self.assertEqual(response.context['today'].orders, orders, zone)
            self.assertEqual(response.context['date'], now.astimezone(ZoneInfo(zone)).date(), zone)


class ExistingInstallationTests(TestCase):
    migration = import_module('hotels.migrations.0002_keep_current_settings')

    def test_existing_installations_keep_their_currency(self):
        self.migration.keep_current_settings(apps, None)
        self.assertFalse(Hotel.objects.exists())
        make_user()
        self.migration.keep_current_settings(apps, None)
        self.assertEqual((Hotel.load().currency, Hotel.load().time_zone), ('INR', 'Asia/Kolkata'))
