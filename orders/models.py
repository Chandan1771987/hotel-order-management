from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models, transaction

MAX_QUANTITY = 2**31 - 1


class MenuItem(models.Model):
    UNCATEGORISED = 'Uncategorised'

    name = models.CharField(max_length=255)
    description = models.CharField(max_length=255, blank=True, default='')
    category = models.CharField(max_length=255, blank=True, default=UNCATEGORISED)
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    available = models.BooleanField(default=True, help_text='Can be ordered')
    photo = models.ImageField(blank=True, default='', max_length=255, upload_to='menu')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'menu_items'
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
    name = models.CharField(max_length=255, blank=True, default='')
    last_name = models.CharField(max_length=255, blank=True, default='')
    house_no = models.CharField(max_length=255, blank=True, default='')
    street = models.CharField(max_length=255, blank=True, default='')
    area = models.CharField(max_length=255, blank=True, default='')
    city = models.CharField(max_length=255, blank=True, default='')
    state = models.CharField(max_length=255, blank=True, default='')
    pincode = models.CharField(max_length=255, blank=True, default='')
    landmark = models.CharField(max_length=255, blank=True, default='')
    email = models.CharField(max_length=255, blank=True, default='')
    phone_no = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    DETAILS = [
        'name', 'last_name', 'house_no', 'street', 'area', 'city', 'state', 'pincode', 'landmark', 'email', 'phone_no',
    ]

    class Meta:
        db_table = 'customer_infos'
        ordering = ['id']

    def __str__(self):
        return f'{self.name} {self.last_name}'.strip() or f'Customer {self.pk}'


class Order(models.Model):
    class Status(models.TextChoices):
        RECEIVED = 'received', 'Received'
        PREPARING = 'preparing', 'Preparing'
        READY = 'ready', 'Ready'
        COMPLETED = 'completed', 'Completed'
        CANCELLED = 'cancelled', 'Cancelled'

    class Type(models.TextChoices):
        IN_PERSON = 'in_person', 'In person'
        ONLINE = 'online', 'Online'

    NEXT_STATUS = {
        Status.RECEIVED: Status.PREPARING,
        Status.PREPARING: Status.READY,
        Status.READY: Status.COMPLETED,
    }
    OPEN_STATUSES = list(NEXT_STATUS)

    # The Rails database has no foreign key constraints and may hold orders whose item is gone.
    menu_item = models.ForeignKey(MenuItem, models.PROTECT, null=True, related_name='orders', db_constraint=False)
    customer = models.ForeignKey(Customer, models.PROTECT, null=True, related_name='orders', db_constraint=False)
    quantity = models.IntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(MAX_QUANTITY)])
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, default=0, editable=False)
    order_type = models.CharField(
        max_length=255, choices=Type.choices, default=Type.IN_PERSON, db_column='order_placed_type',
    )
    status = models.CharField(
        max_length=255, choices=Status.choices, default=Status.RECEIVED, editable=False, db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'orders'
        ordering = ['-id']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._priced_item_id = self.__dict__.get('menu_item_id') if self.pk else None

    def __str__(self):
        return f'Order {self.pk}'

    def save(self, *args, **kwargs):
        if self.menu_item_id != self._priced_item_id:
            self.unit_price = self.menu_item.price
        super().save(*args, **kwargs)
        self._priced_item_id = self.menu_item_id

    @property
    def total(self):
        return self.unit_price * self.quantity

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
        PENDING = 'pending', 'Pending'
        PAID = 'paid', 'Paid'
        FAILED = 'failed', 'Failed'

    order = models.ForeignKey(Order, models.CASCADE, related_name='payments', db_constraint=False)
    status = models.CharField(max_length=255, choices=Status.choices, default=Status.PENDING)
    payment_type = models.CharField(max_length=255, blank=True, default='')
    transaction_id = models.CharField('Transaction ID', max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'order_payment_infos'
        ordering = ['id']


class Delivery(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        DELIVERED = 'delivered', 'Delivered'
        FAILED = 'delivery_failed', 'Delivery failed'

    order = models.ForeignKey(Order, models.CASCADE, related_name='deliveries', db_constraint=False)
    status = models.CharField(max_length=255, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'order_delivery_infos'
        ordering = ['id']
