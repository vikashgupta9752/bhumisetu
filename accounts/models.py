from django.contrib.auth.models import AbstractUser, UserManager
from django.core.validators import RegexValidator
from django.db import models


class CustomUserManager(UserManager):
    """Custom manager ensuring CLI superusers receive the SUPER_ADMIN role automatically."""

    def create_user(self, username, email=None, password=None, **extra_fields):
        if extra_fields.get('is_superuser') or extra_fields.get('is_staff'):
            extra_fields.setdefault('role', CustomUser.Role.SUPER_ADMIN)
        return super().create_user(username, email=email, password=password, **extra_fields)

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields['role'] = CustomUser.Role.SUPER_ADMIN
        return super().create_superuser(username, email=email, password=password, **extra_fields)


class Department(models.Model):
    """Government department responsible for land acquisition projects."""

    name = models.CharField(max_length=150, unique=True)
    code = models.CharField(max_length=20, unique=True)
    ministry_or_sector = models.CharField(max_length=150, blank=True)
    head_of_department = models.CharField(max_length=120, blank=True)
    contact_email = models.EmailField(blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.code})"


class CustomUser(AbstractUser):
    """Extended user model supporting four role-based personas in BhoomiSetu."""

    class Role(models.TextChoices):
        SUPER_ADMIN = 'SUPER_ADMIN', 'Super Administrator'
        OFFICER = 'OFFICER', 'Government Officer'
        LANDOWNER = 'LANDOWNER', 'Landowner'
        DECISION_MAKER = 'DECISION_MAKER', 'Decision Maker'

    phone_validator = RegexValidator(
        regex=r'^[0-9+\-\s]{10,15}$',
        message='Enter a valid contact number (10-15 digits).',
    )

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.LANDOWNER,
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='officers',
    )
    phone_number = models.CharField(
        max_length=15,
        validators=[phone_validator],
        blank=True,
    )
    designation = models.CharField(max_length=120, blank=True)
    district = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = CustomUserManager()

    class Meta:
        ordering = ['username']

    def save(self, *args, **kwargs):
        # Ensure superusers/staff accounts always carry administrative role if unset/default
        if (self.is_superuser or self.is_staff) and self.role == self.Role.LANDOWNER:
            self.role = self.Role.SUPER_ADMIN
        super().save(*args, **kwargs)

    def __str__(self):
        full = self.get_full_name().strip() or self.username
        return f"{full} ({self.effective_role_display})"

    @property
    def is_super_admin(self):
        return self.role == self.Role.SUPER_ADMIN or self.is_superuser or self.is_staff

    @property
    def is_officer(self):
        return not self.is_super_admin and self.role == self.Role.OFFICER

    @property
    def is_landowner(self):
        return not self.is_super_admin and self.role == self.Role.LANDOWNER

    @property
    def is_decision_maker(self):
        return not self.is_super_admin and self.role == self.Role.DECISION_MAKER

    @property
    def effective_role_display(self):
        if self.is_super_admin:
            return self.Role.SUPER_ADMIN.label
        return self.get_role_display()

    @property
    def can_manage_operations(self):
        return self.is_super_admin or self.is_officer

    @property
    def can_view_analytics(self):
        return self.is_super_admin or self.is_decision_maker
