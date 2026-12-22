from decimal import Decimal

from django.test import TestCase

from orders.models import Customer, Delivery, MenuItem, Order, Payment

from .factories import make_item, make_order, make_user


class PriceTests(TestCase):
    def test_an_order_keeps_the_price_it_was_sold_at(self):
        item = make_item(price='60.50')
        order = make_order(item, quantity=2)
        item.price = 80
        item.save()
        order = Order.objects.get(pk=order.pk)
        order.quantity = 3
        order.save()
        self.assertEqual(Order.objects.get(pk=order.pk).total, Decimal('181.50'))

    def test_swapping_the_item_takes_its_price(self):
        order = make_order()
        order.menu_item = make_item(name='Thali', price=150)
        order.save()
        self.assertEqual(Order.objects.get(pk=order.pk).total, 150)


class StatusTests(TestCase):
    def test_statuses_move_one_step_at_a_time(self):
        order = make_order()
        self.assertFalse(order.move_to('completed'))
        for status in ('preparing', 'ready', 'completed'):
            self.assertTrue(order.move_to(status))
        self.assertFalse(order.move_to('cancelled'))
        self.assertEqual(Order.objects.get(pk=order.pk).status, 'completed')

    def test_a_stale_page_cannot_undo_a_cancellation(self):
        order = make_order()
        stale = Order.objects.get(pk=order.pk)
        order.move_to('cancelled')
        self.assertFalse(stale.move_to('preparing'))


class PageTests(TestCase):
    def setUp(self):
        self.client.force_login(make_user())

    def test_every_page_renders(self):
        order = make_order()
        pages = {
            'orders': order.pk, 'menu_items': order.menu_item_id, 'customer_infos': order.customer_id,
            'order_payment_info': order.payment.pk, 'order_delivery_info': order.delivery.pk,
        }
        for prefix, pk in pages.items():
            for path in (f'/{prefix}', f'/{prefix}/new', f'/{prefix}/{pk}', f'/{prefix}/{pk}/edit'):
                with self.subTest(path):
                    self.assertEqual(self.client.get(path).status_code, 200)
            self.assertEqual(self.client.get(f'/{prefix}/{pk}/delete').status_code, 405)
            self.assertEqual(self.client.get(f'/{prefix}/999999').status_code, 404)

    def test_every_page_needs_a_login(self):
        self.client.logout()
        for path in ('/', '/orders', '/menu_items', '/menu_items.json', '/customer_infos', '/order_payment_info', '/order_delivery_info'):
            self.assertRedirects(self.client.get(path), f'/users/sign_in?next={path}')

    def order_data(self, **changes):
        return {'menu_item': make_item().pk, 'quantity': 2, 'order_type': 'online', 'name': 'Asha', 'city': 'Mysuru', **changes}

    def test_placing_an_order(self):
        response = self.client.post('/orders/new', self.order_data())
        order = Order.objects.get()
        self.assertRedirects(response, f'/orders/{order.pk}')
        self.assertEqual((order.total, order.customer.city, order.status), (120, 'Mysuru', 'received'))
        self.assertEqual((order.payment.status, order.payment.payment_type), ('pending', 'online'))
        self.assertEqual(order.delivery.status, 'pending')

    def test_an_invalid_order_saves_nothing_and_keeps_what_was_typed(self):
        off_menu = make_item(available=False)
        for changes in ({'quantity': 0}, {'menu_item': ''}, {'menu_item': off_menu.pk}, {'quantity': 99999999999}):
            response = self.client.post('/orders/new', self.order_data(**changes))
            self.assertContains(response, 'pointing label')
            self.assertContains(response, 'Mysuru')
        self.assertFalse(Order.objects.exists() or Customer.objects.exists())

    def test_an_order_stays_editable_after_its_item_leaves_the_menu(self):
        order = make_order()
        MenuItem.objects.update(available=False)
        data = {'menu_item': order.menu_item_id, 'quantity': 5, 'order_type': 'in_person', 'customer': order.customer_id}
        self.assertRedirects(self.client.post(f'/orders/{order.pk}/edit', data), f'/orders/{order.pk}')
        self.assertEqual(Order.objects.get().quantity, 5)

    def test_changing_status_and_filtering(self):
        order = make_order()
        response = self.client.post(f'/orders/{order.pk}/status', {'status': 'preparing'}, follow=True)
        self.assertContains(response, f'Order {order.pk} is now: Preparing')
        self.assertEqual(len(self.client.get('/orders?status=preparing').context['page']), 1)
        self.assertEqual(len(self.client.get('/orders?status=ready').context['page']), 0)
        response = self.client.post(f'/orders/{order.pk}/status', {'status': 'completed'}, follow=True)
        self.assertContains(response, 'be changed to that status')

    def test_status_change_never_redirects_to_another_site(self):
        order = make_order()
        response = self.client.post(f'/orders/{order.pk}/status', {'status': 'preparing'}, HTTP_REFERER='https://elsewhere.example/')
        self.assertRedirects(response, '/orders')

    def test_deleting_an_order_removes_its_payment_and_delivery(self):
        self.client.post(f'/orders/{make_order().pk}/delete')
        self.assertFalse(Order.objects.exists() or Payment.objects.exists() or Delivery.objects.exists())

    def test_items_and_customers_with_orders_are_kept(self):
        order = make_order()
        for path in (f'/menu_items/{order.menu_item_id}/delete', f'/customer_infos/{order.customer_id}/delete'):
            self.assertContains(self.client.post(path, follow=True), 'because it has orders')
        self.assertTrue(MenuItem.objects.exists() and Customer.objects.exists())

    def test_one_payment_and_delivery_per_order(self):
        order = make_order()
        for prefix, status in (('order_payment_info', 'paid'), ('order_delivery_info', 'delivered')):
            self.assertContains(self.client.post(f'/{prefix}/new', {'order': order.pk, 'status': status}), 'already has one')
        self.client.post(f'/order_payment_info/{order.payment.pk}/edit', {'order': order.pk, 'status': 'paid', 'payment_type': 'upi'})
        self.assertEqual(Payment.objects.get().status, 'paid')

    def test_menu_items(self):
        self.assertContains(self.client.post('/menu_items/new', {'name': 'Dosa', 'price': 'sixty'}), 'Enter a number')
        self.assertContains(self.client.post('/menu_items/new', {'name': 'Dosa', 'price': '-1'}), 'greater than or equal to 0')
        self.client.post('/menu_items/new', {'name': 'Dosa', 'price': '60.50', 'category': ' '})
        self.assertEqual(MenuItem.objects.get().category, 'Uncategorised')
        self.assertFalse(MenuItem.objects.get().available)

    def test_menu_search_and_filter(self):
        make_item(name='Idli', category='Breakfast')
        make_item(name='Thali', category='Lunch')
        make_item(name='Idli Fry', category='Lunch', available=False)
        self.assertEqual([item.name for item in self.client.get('/menu_items?category=Lunch').context['page']], ['Idli Fry', 'Thali'])
        data = self.client.get('/menu_items.json?name=idl').json()
        self.assertEqual(([item['text'] for item in data['items']], data['count'], data['more']), (['Idli'], 1, False))

    def test_pages_of_results(self):
        item = make_item()
        for _ in range(12):
            make_order(item)
        for query, size in {'': 10, '?page=2': 2, '?page=99': 2, '?page=x': 10, '?per_page=5': 5, '?per_page=-1': 10}.items():
            self.assertEqual(len(self.client.get(f'/orders{query}').context['page']), size, query)
        with self.assertNumQueries(7):
            self.client.get('/orders')
