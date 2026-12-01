from decimal import Decimal
from django.conf import settings
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models


class Landowner(models.Model):
    """Landowner profile linked optionally to an authenticated landowner user account."""

    phone_validator = RegexValidator(
        regex=r'^[0-9+\-\s]{10,15}$',
        message='Enter a valid phone number (10-15 digits).',
    )

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='landowner_profile',
    )
    full_name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=15, validators=[phone_validator])
    address = models.TextField()
    district = models.CharField(max_length=100, db_index=True)
    state = models.CharField(max_length=100)
    registration_date = models.DateField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['full_name']

    def __str__(self):
        return f"{self.full_name} ({self.district})"


class LandParcel(models.Model):
    """Individual land parcel mapped to a landowner and an acquisition project."""

    class LandType(models.TextChoices):
        AGRICULTURAL = 'AGRICULTURAL', 'Agricultural'
        RESIDENTIAL = 'RESIDENTIAL', 'Residential'
        COMMERCIAL = 'COMMERCIAL', 'Commercial'
        INDUSTRIAL = 'INDUSTRIAL', 'Industrial'
        BARREN = 'BARREN', 'Barren / Waste Land'

    class OwnershipStatus(models.TextChoices):
        FREEHOLD = 'FREEHOLD', 'Freehold'
        LEASEHOLD = 'LEASEHOLD', 'Leasehold'
        JOINT = 'JOINT', 'Joint Ownership'
        DISPUTED = 'DISPUTED', 'Disputed'

    class AcquisitionStatus(models.TextChoices):
        IDENTIFIED = 'IDENTIFIED', 'Identified'
        SURVEYED = 'SURVEYED', 'Surveyed'
        VALUED = 'VALUED', 'Valued'
        NOTICE_ISSUED = 'NOTICE_ISSUED', 'Notice Issued'
        UNDER_OBJECTION = 'UNDER_OBJECTION', 'Under Objection'
        COMPENSATION_PENDING = 'COMPENSATION_PENDING', 'Compensation Pending'
        ACQUIRED = 'ACQUIRED', 'Acquired'

    survey_number = models.CharField(max_length=50, db_index=True)
    khasra_number = models.CharField(max_length=50)
    landowner = models.ForeignKey(
        Landowner,
        on_delete=models.PROTECT,
        related_name='land_parcels',
    )
    project = models.ForeignKey(
        'projects.AcquisitionProject',
        on_delete=models.PROTECT,
        related_name='land_parcels',
    )
    district = models.CharField(max_length=100, db_index=True)
    village = models.CharField(max_length=120, db_index=True)
    land_area = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text='Land area in Acres.',
    )
    land_type = models.CharField(
        max_length=20,
        choices=LandType.choices,
        default=LandType.AGRICULTURAL,
    )
    ownership_status = models.CharField(
        max_length=20,
        choices=OwnershipStatus.choices,
        default=OwnershipStatus.FREEHOLD,
    )
    estimated_market_value = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('1.00'))],
        help_text='Estimated total market value in INR (Demonstration value).',
    )
    acquisition_status = models.CharField(
        max_length=25,
        choices=AcquisitionStatus.choices,
        default=AcquisitionStatus.IDENTIFIED,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['project', 'survey_number', 'khasra_number'],
                name='unique_parcel_per_project',
            )
        ]

    def __str__(self):
        return f"Survey {self.survey_number} / Khasra {self.khasra_number} ({self.village})"
