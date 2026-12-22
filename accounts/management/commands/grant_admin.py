from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from accounts.models import User


class Command(BaseCommand):
    help = 'Make an existing user an approved admin'

    def add_arguments(self, parser):
        parser.add_argument('email')

    def handle(self, *args, email, **options):
        user = User.objects.filter(email=email.strip().lower()).first()
        if user is None:
            raise CommandError(f'No user found with email {email!r}')
        user.role = User.Role.ADMIN
        user.is_active = True
        user.approved_at = user.approved_at or timezone.now()
        user.save()
        self.stdout.write(f'{user.email} is now an admin.')
