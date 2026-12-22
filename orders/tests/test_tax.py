from decimal import Decimal
from importlib import import_module

from django.apps import apps
from django.test import TestCase

from hotels.tests.factories import make_hotel
from orders.models import Order

from .factories import make_item, make_order, make_user


class TaxTests(TestCase):
    def order(self, price, quantity=1, **hotel):
        make_hotel(**hotel)
        return make_order(make_item(price=price), quantity=quantity)

    def test_tax_on_top_of_the_price(self):
        order = self.order('9.99', 3, tax_rate='8.875', prices_include_tax=False)
        self.assertEqual((order.subtotal, order.tax, order.total), (Decimal('29.97'), Decimal('2.66'), Decimal('32.63')))

    def test_tax_inside_the_price(self):
        order = self.order('118', 2, tax_rate='18')
        self.assertEqual((order.subtotal, order.tax, order.total), (200, 36, 236))

    def test_tax_is_rounded_to_the_currency(self):
        self.assertEqual(self.order('105', currency='JPY', tax_rate='10', prices_include_tax=False).tax, 11)
        self.assertEqual(self.order('1.234', currency='KWD', tax_rate='5', prices_include_tax=False).tax, Decimal('0.062'))

    def test_no_tax(self):
        order = self.order('60.50', 2)
        self.assertEqual((order.tax, order.total), (0, 121))

    def test_past_orders_keep_their_tax(self):
        order = self.order('100', tax_rate='10', prices_include_tax=False)
        make_hotel(tax_rate='20', prices_include_tax=False)
        order.quantity = 2
        order.save()
        self.assertEqual(Order.objects.get().total, 220)
        order.menu_item = make_item(name='Thali', price=50)
        order.save()
        self.assertEqual(Order.objects.get().total, 120)

    def test_pages_show_the_tax(self):
        order = self.order('100', tax_name='VAT', tax_rate='12.5', prices_include_tax=False, language='en')
        self.client.force_login(make_user(role='admin'))
        response = self.client.get(f'/orders/{order.pk}')
        for text in ('VAT (12.5%)', '$12.50', '$112.50'):
            self.assertContains(response, text)
        total = self.client.get('/admin/earnings').context['total']
        self.assertEqual((total.sales, total.tax), (Decimal('112.5'), Decimal('12.5')))
        self.assertEqual(self.client.get('/admin/popular_items').context['sold'][0].sales, Decimal('112.5'))

    def test_existing_orders_get_a_total(self):
        order = self.order('60.50', 2)
        Order.objects.update(total=0)
        import_module('orders.migrations.0004_fill_totals').fill_totals(apps, None)
        order.refresh_from_db()
        self.assertEqual(order.total, 121)
