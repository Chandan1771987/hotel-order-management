from decimal import ROUND_HALF_UP, Decimal

from django import template

register = template.Library()


@register.filter
def rupees(amount):
    return f'₹{Decimal(amount).quantize(Decimal("0.01"), ROUND_HALF_UP):,}'


@register.filter
def humanize_value(value):
    return str(value or '').replace('_', ' ').capitalize()


@register.filter
def page_numbers(paginator, number):
    return paginator.get_elided_page_range(number, on_each_side=2, on_ends=1)
