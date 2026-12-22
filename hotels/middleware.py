from django.conf import settings
from django.utils import timezone, translation

from .models import Hotel, active_hotel


def language_for(request, hotel):
    chosen = request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME)
    if chosen in dict(settings.LANGUAGES):
        return chosen
    return translation.get_language_from_request(request) if hotel.pk is None else hotel.language


class HotelMiddleware:
    """Handles each request in the hotel's time zone, currency and language."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.hotel = Hotel.load()
        token = active_hotel.set(request.hotel)
        try:
            with timezone.override(request.hotel.zone), translation.override(language_for(request, request.hotel)):
                response = self.get_response(request)
                response.headers.setdefault('Content-Language', translation.get_language())
                return response
        finally:
            active_hotel.reset(token)


def hotel(request):
    return {'hotel': getattr(request, 'hotel', None) or Hotel()}
