from django import forms
from django.conf import settings
from django.utils.crypto import constant_time_compare, salted_hmac
from django.utils.translation import gettext_lazy as _

from orders.models import Order

from .models import Hotel
from .places import country_choices, currency_choices, time_zone_choices


def setup_code():
    return salted_hmac('hotels.setup', 'first admin').hexdigest()[:12]


class HotelForm(forms.ModelForm):
    class Meta:
        model = Hotel
        fields = ['name', 'country', 'currency', 'time_zone', 'language', 'tax_name', 'tax_rate', 'prices_include_tax']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        choices = {
            'country': country_choices(), 'currency': currency_choices(),
            'time_zone': time_zone_choices(), 'language': settings.LANGUAGES,
        }
        for name, options in choices.items():
            if self.instance.pk is None:
                options = [('', ''), *options]
            self.fields[name] = forms.ChoiceField(
                label=self.fields[name].label, choices=options, widget=forms.Select(attrs={'class': 'searchable'}),
            )

    def clean_currency(self):
        currency = self.cleaned_data['currency']
        if self.instance.pk and currency != Hotel.load().currency and Order.objects.exists():
            raise forms.ValidationError(_("The currency can't change once orders have been taken."))
        return currency


class SetupCodeForm(forms.Form):
    code = forms.CharField(label=_('Setup code'), help_text=_("Shown in the server's log, so that only the owner can finish the setup."))

    def clean_code(self):
        code = self.cleaned_data['code'].strip()
        if not constant_time_compare(code, setup_code()):
            raise forms.ValidationError(_('That is not the setup code.'))
        return code
