
import os
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model


class Command(BaseCommand):
    help = "Reset production administrator credentials"

    def handle(self, *args, **kwargs):
        username = os.environ.get("BOOTSTRAP_ADMIN_USERNAME")
        password = os.environ.get("BOOTSTRAP_ADMIN_PASSWORD")

        if not username or not password:
            raise CommandError("Admin credentials are missing.")

        User = get_user_model()

        user = User.objects.filter(username=username).first()

        if not user:
            raise CommandError("Admin user does not exist.")

        user.set_password(password)
        user.is_active = True
        user.is_staff = True
        user.is_superuser = True
        user.role = User.Role.SUPER_ADMIN
        user.save()

        self.stdout.write(self.style.SUCCESS("Admin password reset successfully."))

