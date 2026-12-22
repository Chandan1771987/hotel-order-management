import re
from datetime import timedelta
from pathlib import Path

from babel.messages.mofile import read_mo
from babel.messages.pofile import read_po
from django.conf import settings
from django.core import mail
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from orders.tests.factories import make_item, make_order, make_user

from .factories import make_hotel

LANGUAGES = [code for code, _name in settings.LANGUAGES if code != 'en']
PAGES = (
    'order_list', 'order_new', 'menu_list', 'menu_new', 'customer_list', 'customer_new', 'payment_list', 'payment_new',
    'delivery_list', 'delivery_new', 'dashboard', 'earnings', 'analytics', 'popular_items', 'planner', 'staff', 'hotel_settings',
    'account',
)


def names(text):
    return set(re.findall(r'%\(\w+\)s', text))


class TranslationFileTests(TestCase):
    def test_every_text_is_translated(self):
        for code in LANGUAGES:
            folder = Path(settings.LOCALE_PATHS[0], code, 'LC_MESSAGES')
            with (folder / 'django.po').open('rb') as source, (folder / 'django.mo').open('rb') as built:
                texts, ready = read_po(source), read_mo(built)
            for message in texts:
                if not message.id:
                    continue
                originals = message.id if message.pluralizable else (message.id,)
                translated = message.string if message.pluralizable else (message.string,)
                with self.subTest(language=code, text=originals[0]):
                    self.assertFalse(message.fuzzy)
                    for text in translated:
                        self.assertTrue(text)
                        self.assertEqual(names(text), names(originals[-1]))
                    built_texts = ready[message.id].string
                    self.assertEqual(tuple(built_texts) if message.pluralizable else (built_texts,), tuple(translated))


class LanguageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        make_hotel(country='MX', currency='MXN', language='es')
        cls.admin = make_user(role='admin')
        item = make_item()
        for days_ago in range(40):
            make_order(item, created_at=timezone.now() - timedelta(days=days_ago))

    def setUp(self):
        self.client.force_login(self.admin)

    def test_the_hotel_language_is_the_default(self):
        response = self.client.get('/orders')
        self.assertContains(response, '<html lang="es">')
        self.assertContains(response, 'Nuevo pedido')

    def test_each_person_can_switch(self):
        self.client.post('/i18n/setlang/', {'language': 'ar'}, headers={'referer': 'http://testserver/orders'})
        response = self.client.get('/orders')
        self.assertContains(response, '<html lang="ar" dir="rtl">')
        self.assertContains(response, 'semantic.rtl.min.css')
        self.assertContains(response, 'طلب جديد')

    def test_every_page_opens_in_every_language(self):
        for code in LANGUAGES:
            self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = code
            for page in PAGES:
                with self.subTest(language=code, page=page):
                    self.assertContains(self.client.get(reverse(page)), f'<html lang="{code}"')

    def test_reset_email_is_translated(self):
        self.client.logout()
        make_user(email='ana@example.com')
        self.client.post(reverse('password_reset'), {'email': 'ana@example.com'})
        self.assertIn('Restablece tu contraseña', mail.outbox[0].subject)
        self.assertIn('¡Hola, ana@example.com!', mail.outbox[0].body)
