from contextlib import contextmanager
from contextvars import ContextVar
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from babel.numbers import format_currency, get_currency_precision
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.functional import cached_property
from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _

from .places import locale_for

active_hotel = ContextVar('active_hotel', default=None)


class Hotel(models.Model):
    """The settings of the one hotel this installation runs."""

    name = models.CharField(_('hotel name'), max_length=255, default='Hotel Order Management')
    country = models.CharField(_('country'), max_length=2, default='US')
    currency = models.CharField(_('currency'), max_length=3, default='USD')
    time_zone = models.CharField(_('time zone'), max_length=64, default='UTC')
    language = models.CharField(_('language'), max_length=10, default='en')
    tax_name = models.CharField(_('tax name'), max_length=40, blank=True, default='', help_text=_('For example VAT or GST.'))
    tax_rate = models.DecimalField(
        _('tax rate (%)'), max_digits=6, decimal_places=3, default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)], help_text=_('Use 0 if you do not charge tax.'),
    )
    prices_include_tax = models.BooleanField(_('menu prices already include tax'), default=True)

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)
        self.__dict__.pop('precision', None)
        if active_hotel.get():
            active_hotel.set(self)

    @classmethod
    def load(cls):
        return cls.objects.filter(pk=1).first() or cls()

    @classmethod
    def current(cls):
        return active_hotel.get() or cls.load()

    @contextmanager
    def in_use(self):
        """Runs a block of code with this hotel's currency and time zone."""
        token = active_hotel.set(self)
        try:
            with timezone.override(self.zone):
                yield self
        finally:
            active_hotel.reset(token)

    @property
    def zone(self):
        return ZoneInfo(self.time_zone)

    @property
    def locale(self):
        return locale_for(get_language(), self.country)

    @cached_property
    def precision(self):
        return get_currency_precision(self.currency)

    def round(self, amount):
        return Decimal(amount).quantize(Decimal(1).scaleb(-self.precision), ROUND_HALF_UP)

    def money(self, amount):
        return format_currency(self.round(amount), self.currency, locale=self.locale)
