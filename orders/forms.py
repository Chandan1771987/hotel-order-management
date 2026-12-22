from decimal import Decimal

from django import forms
from django.db.models import Q
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy, ngettext

from hotels.models import Hotel

from .models import Customer, Delivery, MenuItem, Order, Payment


class MenuItemForm(forms.ModelForm):
    class Meta:
        model = MenuItem
        fields = ['name', 'description', 'price', 'category', 'available', 'photo']
        widgets = {'category': forms.TextInput(attrs={'list': 'categories'})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.hotel = Hotel.current()
        self.fields['price'].label = _('Price (%(currency)s)') % {'currency': self.hotel.currency}
        self.fields['price'].widget.attrs.update(min=0, step=str(Decimal(1).scaleb(-self.hotel.precision)))
        if self.instance.pk:
            self.initial['price'] = self.hotel.round(self.instance.price)

    def clean_price(self):
        price = self.cleaned_data['price']
        if price != self.hotel.round(price):
            raise forms.ValidationError(ngettext(
                '%(currency)s prices can have at most %(count)s decimal place.',
                '%(currency)s prices can have at most %(count)s decimal places.', self.hotel.precision,
            ) % {'currency': self.hotel.currency, 'count': self.hotel.precision})
        return price


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = Customer.DETAILS


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['menu_item', 'quantity', 'order_type']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['menu_item'].queryset = MenuItem.objects.filter(
            Q(available=True) | Q(pk=self.instance.menu_item_id)
        )


class OrderEditForm(OrderForm):
    class Meta(OrderForm.Meta):
        fields = ['menu_item', 'quantity', 'order_type', 'customer']
        widgets = {'customer': forms.NumberInput}
        labels = {'customer': gettext_lazy('Customer ID')}


class OneRecordPerOrderForm(forms.ModelForm):
    def clean_order(self):
        order = self.cleaned_data['order']
        if self.instance.pk is None and self._meta.model.objects.filter(order=order).exists():
            raise forms.ValidationError(_('That order already has one.'))
        return order


class PaymentForm(OneRecordPerOrderForm):
    class Meta:
        model = Payment
        fields = ['order', 'status', 'payment_type', 'transaction_id']
        widgets = {'order': forms.NumberInput}
        labels = {'order': gettext_lazy('Order ID')}


class DeliveryForm(OneRecordPerOrderForm):
    class Meta:
        model = Delivery
        fields = ['order', 'status']
        widgets = {'order': forms.NumberInput}
        labels = {'order': gettext_lazy('Order ID')}
