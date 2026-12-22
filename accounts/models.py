from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **fields):
        user = self.model(email=email, **fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def awaiting_approval(self):
        return self.filter(approved_at=None, is_active=True)


class User(AbstractBaseUser):
    class Role(models.TextChoices):
        STAFF = 'staff', 'Staff'
        ADMIN = 'admin', 'Admin'

    email = models.EmailField(max_length=255, unique=True, error_messages={'unique': 'That email is already registered.'})
    password = models.CharField(max_length=255, db_column='encrypted_password')
    last_login = None
    role = models.CharField(max_length=255, choices=Role.choices, default=Role.STAFF)
    is_active = models.BooleanField(default=True, db_column='active')
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'

    class Meta:
        db_table = 'users'

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN

    @property
    def is_approved(self):
        return self.approved_at is not None

    @property
    def can_log_in(self):
        return self.is_active and self.is_approved

    def approve(self):
        if not self.is_approved:
            self.approved_at = timezone.now()
            self.save()
