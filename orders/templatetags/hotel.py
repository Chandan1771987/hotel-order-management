from decimal import ROUND_HALF_UP, Decimal

from babel.numbers import format_decimal, format_percent
from django import template
from django.utils.translation import gettext as _

from hotels.models import Hotel

register = template.Library()


@register.filter
def money(amount):
    return Hotel.current().money(amount)


@register.filter
def one_decimal(value):
    return format_decimal(round(value, 1), '#,##0.0', locale=Hotel.current().locale)


@register.filter
def percent(rate):
    return format_percent(Decimal(rate) / 100, '#,##0.###%', locale=Hotel.current().locale)


@register.filter
def share(fraction):
    """The size of a fraction as a whole percentage, without its sign."""
    return '–' if fraction is None else format_percent(abs(fraction), '#,##0%', locale=Hotel.current().locale)


@register.filter
def humanize_value(value):
    text = str(value or '').replace('_', ' ').capitalize()
    return _(text) if text else ''


@register.filter
def page_numbers(paginator, number):
    return paginator.get_elided_page_range(number, on_each_side=2, on_ends=1)


def round_half_up(number):
    return int(Decimal(number).quantize(Decimal(1), ROUND_HALF_UP))


def percent_change(current, previous):
    if not previous:
        return None
    return round_half_up(Decimal(current - previous) * 100 / Decimal(previous))


@register.simple_tag
def change_label(current, previous, period):
    change = percent_change(current, previous)
    if change is None:
        return _('Nothing to compare with: %(period)s') % {'period': period}
    if change == 0:
        return _('Same as: %(period)s') % {'period': period}
    arrow = '▲' if change > 0 else '▼'
    return _('%(change)s compared with: %(period)s') % {'change': f'{arrow} {share(Decimal(change) / 100)}', 'period': period}


@register.inclusion_tag('reports/_tile.html')
def tile(label, value, note):
    return {'label': label, 'value': value, 'note': note}


@register.filter
def share_of(part, total):
    return share(Decimal(round_half_up(Decimal(part) * 100 / Decimal(total))) / 100 if total else None)
