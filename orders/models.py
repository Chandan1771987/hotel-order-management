from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models, transaction
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _

from hotels.models import Hotel

MAX_QUANTITY = 100_000


class MenuItem(models.Model):
    UNCATEGORISED = 'Uncategorised'

    name = models.CharField(_('name'), max_length=255)
    description = models.CharField(_('description'), max_length=255, blank=True, default='')
    category = models.CharField(_('category'), max_length=255, blank=True, default=UNCATEGORISED)
    price = models.DecimalField(_('price'), max_digits=12, decimal_places=3, validators=[MinValueValidator(0)])
    available = models.BooleanField(_('available'), default=True, help_text=_('Can be ordered'))
    photo = models.ImageField(_('photo'), blank=True, default='', max_length=255, upload_to='menu')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('menu item')
        ordering = ['category', 'name', 'id']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.category = self.category.strip() or self.UNCATEGORISED
        super().save(*args, **kwargs)

    @classmethod
    def categories(cls):
        return cls.objects.order_by('category').values_list('category', flat=True).distinct()


class Customer(models.Model):
    name = models.CharField(_('name'), max_length=255, blank=True, default='')
    last_name = models.CharField(_('last name'), max_length=255, blank=True, default='')
    house_no = models.CharField(_('building'), max_length=255, blank=True, default='')
    street = models.CharField(_('street'), max_length=255, blank=True, default='')
    area = models.CharField(_('area'), max_length=255, blank=True, default='')
    city = models.CharField(_('city'), max_length=255, blank=True, default='')
    state = models.CharField(_('state or region'), max_length=255, blank=True, default='')
    pincode = models.CharField(_('postal code'), max_length=255, blank=True, default='')
    landmark = models.CharField(_('landmark'), max_length=255, blank=True, default='')
    email = models.CharField(_('email'), max_length=255, blank=True, default='')
    phone_no = models.CharField(_('phone'), max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    DETAILS = [
        'name', 'last_name', 'house_no', 'street', 'area', 'city', 'state', 'pincode', 'landmark', 'email', 'phone_no',
    ]

    class Meta:
        verbose_name = _('customer')
        ordering = ['id']

    def __str__(self):
        return f'{self.name} {self.last_name}'.strip() or gettext('Customer %(number)s') % {'number': self.pk}


class Order(models.Model):
    class Status(models.TextChoices):
        RECEIVED = 'received', _('Received')
        PREPARING = 'preparing', _('Preparing')
        READY = 'ready', _('Ready')
        COMPLETED = 'completed', _('Completed')
        CANCELLED = 'cancelled', _('Cancelled')

    class Type(models.TextChoices):
        IN_PERSON = 'in_person', _('In person')
        ONLINE = 'online', _('Online')

    NEXT_STATUS = {
        Status.RECEIVED: Status.PREPARING,
        Status.PREPARING: Status.READY,
        Status.READY: Status.COMPLETED,
    }
    OPEN_STATUSES = list(NEXT_STATUS)

    menu_item = models.ForeignKey(MenuItem, models.PROTECT, verbose_name=_('menu item'), related_name='orders')
    customer = models.ForeignKey(Customer, models.PROTECT, verbose_name=_('customer'), related_name='orders')
    quantity = models.IntegerField(_('quantity'), default=1, validators=[MinValueValidator(1), MaxValueValidator(MAX_QUANTITY)])
    unit_price = models.DecimalField(max_digits=12, decimal_places=3, default=0, editable=False)
    tax_rate = models.DecimalField(max_digits=6, decimal_places=3, default=0, editable=False)
    prices_include_tax = models.BooleanField(default=True, editable=False)
    tax = models.DecimalField(max_digits=20, decimal_places=3, default=0, editable=False)
    total = models.DecimalField(max_digits=20, decimal_places=3, default=0, editable=False)
    order_type = models.CharField(_('order type'), max_length=255, choices=Type.choices, default=Type.IN_PERSON)
    status = models.CharField(
        _('status'), max_length=255, choices=Status.choices, default=Status.RECEIVED, editable=False, db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('order')
        ordering = ['-id']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._priced_item_id = self.__dict__.get('menu_item_id') if self.pk else None

    def __str__(self):
        return f'Order {self.pk}'

    def save(self, *args, **kwargs):
        if self.menu_item_id != self._priced_item_id:
            self.take_price()
        self.work_out_total()
        super().save(*args, **kwargs)
        self._priced_item_id = self.menu_item_id

    def take_price(self):
        hotel = Hotel.current()
        self.unit_price = self.menu_item.price
        self.tax_rate = hotel.tax_rate
        self.prices_include_tax = hotel.prices_include_tax

    def work_out_total(self):
        price = Decimal(self.unit_price) * self.quantity
        rate = Decimal(self.tax_rate)
        taxed_at = 100 + rate if self.prices_include_tax else 100
        self.tax = Hotel.current().round(price * rate / taxed_at)
        self.total = price if self.prices_include_tax else price + self.tax

    @property
    def subtotal(self):
        return self.total - self.tax

    @property
    def payment(self):
        return next(iter(self.payments.all()), None)

    @property
    def delivery(self):
        return next(iter(self.deliveries.all()), None)

    @property
    def available_statuses(self):
        if self.status not in self.OPEN_STATUSES:
            return []
        return [self.NEXT_STATUS[self.status], self.Status.CANCELLED]

    def move_to(self, status):
        with transaction.atomic():
            self.status = Order.objects.select_for_update().get(pk=self.pk).status
            if status not in self.available_statuses:
                return False
            self.status = status
            self.save(update_fields=['status', 'updated_at'])
        return True

    @classmethod
    def place(cls, order, customer):
        with transaction.atomic():
            customer.save()
            order.customer = customer
            order.save()
            Payment.objects.create(order=order, payment_type=order.order_type)
            Delivery.objects.create(order=order)
        return order


class Payment(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', _('Pending')
        PAID = 'paid', _('Paid')
        FAILED = 'failed', _('Failed')

    order = models.ForeignKey(Order, models.CASCADE, verbose_name=_('order'), related_name='payments')
    status = models.CharField(_('status'), max_length=255, choices=Status.choices, default=Status.PENDING)
    payment_type = models.CharField(_('payment type'), max_length=255, blank=True, default='')
    transaction_id = models.CharField(_('transaction ID'), max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('payment')
        ordering = ['id']


class Delivery(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', _('Pending')
        DELIVERED = 'delivered', _('Delivered')
        FAILED = 'delivery_failed', _('Delivery failed')

    order = models.ForeignKey(Order, models.CASCADE, verbose_name=_('order'), related_name='deliveries')
    status = models.CharField(_('status'), max_length=255, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('delivery')
        ordering = ['id']
