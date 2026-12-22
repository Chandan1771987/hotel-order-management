import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_not_required
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _

from accounts.forms import SignUpForm
from accounts.models import User
from reports.access import admin_required

from .forms import HotelForm, SetupCodeForm, setup_code
from .models import Hotel
from .places import countries

logger = logging.getLogger(__name__)


@login_not_required
def setup(request):
    if User.objects.exists():
        return redirect('home')
    hotel = Hotel.load()
    initial = {} if hotel.pk else {'name': '', 'country': '', 'currency': '', 'time_zone': '', 'language': ''}
    forms = [HotelForm(request.POST or None, instance=hotel, initial=initial), SignUpForm(request.POST or None)]
    if not settings.DEBUG:
        forms.append(SetupCodeForm(request.POST or None))
        logger.warning('Setup code: %s', setup_code())

    if all([form.is_valid() for form in forms]):
        with transaction.atomic():
            Hotel.objects.get_or_create(pk=1)
            Hotel.objects.select_for_update().get(pk=1)
            if User.objects.exists():
                return redirect('home')
            forms[0].save()
            admin = forms[1].save(commit=False)
            admin.role = User.Role.ADMIN
            admin.approved_at = timezone.now()
            admin.save()
        login(request, admin)
        messages.success(request, _('Your hotel is ready. Start by adding your menu.'))
        return redirect('menu_list')
    return render(request, 'hotels/setup.html', {'forms': forms, 'countries': countries()})


@admin_required
def edit(request):
    form = HotelForm(request.POST or None, instance=Hotel.load())
    if form.is_valid():
        form.save()
        messages.success(request, _('The hotel settings were saved.'))
        return redirect('hotel_settings')
    return render(request, 'hotels/settings.html', {'form': form, 'countries': countries()})
