from functools import lru_cache
from zoneinfo import available_timezones

from babel import Locale, UnknownLocaleError
from babel.core import get_global
from babel.languages import get_official_languages
from babel.numbers import get_currency_name, get_territory_currencies
from django.conf import settings
from django.utils.translation import get_language

MAIN_TIME_ZONES = {
    'AR': 'America/Argentina/Buenos_Aires', 'AU': 'Australia/Sydney', 'BR': 'America/Sao_Paulo', 'CA': 'America/Toronto',
    'CL': 'America/Santiago', 'CN': 'Asia/Shanghai', 'EC': 'America/Guayaquil', 'ES': 'Europe/Madrid',
    'ID': 'Asia/Jakarta', 'KZ': 'Asia/Almaty', 'MN': 'Asia/Ulaanbaatar', 'MX': 'America/Mexico_City',
    'MY': 'Asia/Kuala_Lumpur', 'NZ': 'Pacific/Auckland', 'PF': 'Pacific/Tahiti', 'PT': 'Europe/Lisbon',
    'RU': 'Europe/Moscow', 'US': 'America/New_York',
}


@lru_cache
def countries():
    """Suggested settings for each country, keyed by its two-letter code."""
    zones = {}
    for zone, territory in sorted(get_global('zone_territories').items()):
        if zone in available_timezones():
            zones.setdefault(territory, []).append(zone)
    supported = dict(settings.LANGUAGES)
    result = {}
    for code in Locale('en').territories:
        currencies = get_territory_currencies(code) if len(code) == 2 and code.isalpha() else []
        if not currencies or code not in zones:
            continue
        languages = [language for language in get_official_languages(code) if language in supported]
        result[code] = {
            'currency': currencies[0],
            'zones': zones[code],
            'zone': MAIN_TIME_ZONES.get(code, zones[code][0]),
            'language': languages[0] if languages else 'en',
        }
    return result


def country_choices():
    names = Locale.parse(get_language() or 'en', sep='-').territories
    return sorted(((code, names.get(code, code)) for code in countries()), key=lambda choice: choice[1])


def currency_choices():
    locale = Locale.parse(get_language() or 'en', sep='-')
    codes = {currency for code in countries() for currency in get_territory_currencies(code)}
    return [(code, f'{code} – {get_currency_name(code, locale=locale)}') for code in sorted(codes)]


@lru_cache
def time_zone_choices():
    zones = sorted(zone for country in countries().values() for zone in country['zones'])
    return [('UTC', 'UTC'), *((zone, zone.replace('_', ' ')) for zone in zones)]


def locale_for(language, country):
    """The formatting rules for a language as it is used in a country, such as en_IN."""
    base = Locale.parse(language or 'en', sep='-').language
    try:
        return Locale.parse(f'{base}_{country}')
    except (UnknownLocaleError, ValueError):
        return Locale(base)
