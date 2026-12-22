from hotels.models import Hotel


def make_hotel(**fields):
    hotel = Hotel(**{'name': 'Test Hotel', **fields})
    hotel.save()
    return hotel
