from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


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
        STAFF = 'staff', _('Staff')
        ADMIN = 'admin', _('Admin')

    email = models.EmailField(_('email'), max_length=255, unique=True, error_messages={'unique': _('That email is already registered.')})
    last_login = None
    role = models.CharField(max_length=255, choices=Role.choices, default=Role.STAFF)
    is_active = models.BooleanField(default=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'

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
