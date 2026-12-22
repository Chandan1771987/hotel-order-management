from django import forms
from django.db.models import Q

from .models import Customer, Delivery, MenuItem, Order, Payment


class MenuItemForm(forms.ModelForm):
    class Meta:
        model = MenuItem
        fields = ['name', 'description', 'price', 'category', 'available', 'photo']
        widgets = {'category': forms.TextInput(attrs={'list': 'categories'})}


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
        self.fields['menu_item'].required = True
        self.fields['menu_item'].queryset = MenuItem.objects.filter(
            Q(available=True) | Q(pk=self.instance.menu_item_id)
        )


class OrderEditForm(OrderForm):
    class Meta(OrderForm.Meta):
        fields = ['menu_item', 'quantity', 'order_type', 'customer']
        widgets = {'customer': forms.NumberInput}
        labels = {'customer': 'Customer ID'}


class OneRecordPerOrderForm(forms.ModelForm):
    def clean_order(self):
        order = self.cleaned_data['order']
        if self.instance.pk is None and self._meta.model.objects.filter(order=order).exists():
            raise forms.ValidationError('That order already has one.')
        return order


class PaymentForm(OneRecordPerOrderForm):
    class Meta:
        model = Payment
        fields = ['order', 'status', 'payment_type', 'transaction_id']
        widgets = {'order': forms.NumberInput}
        labels = {'order': 'Order ID'}


class DeliveryForm(OneRecordPerOrderForm):
    class Meta:
        model = Delivery
        fields = ['order', 'status']
        widgets = {'order': forms.NumberInput}
        labels = {'order': 'Order ID'}
