import uuid
from decimal import Decimal
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Compensation(models.Model):
    """
    Compensation record for an acquired land parcel.
    Uses a clearly labeled simplified academic demonstration formula.
    """

    class PaymentStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        APPROVED = 'APPROVED', 'Approved for Disbursement'
        PROCESSING = 'PROCESSING', 'Processing'
        PAID = 'PAID', 'Paid (Demonstration Record)'
        ON_HOLD = 'ON_HOLD', 'On Hold'

    compensation_id = models.CharField(
        max_length=30,
        unique=True,
        editable=False,
        verbose_name='Compensation ID',
    )
    land_parcel = models.OneToOneField(
        'land_records.LandParcel',
        on_delete=models.PROTECT,
        related_name='compensation',
    )
    landowner = models.ForeignKey(
        'land_records.Landowner',
        on_delete=models.PROTECT,
        related_name='compensations',
    )
    project = models.ForeignKey(
        'projects.AcquisitionProject',
        on_delete=models.PROTECT,
        related_name='compensations',
    )
    land_area = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    market_value = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('1.00'))],
        help_text='Base market value in INR.',
    )
    solatium_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('30.00'),
        help_text='Academic demonstration solatium percentage.',
    )
    rehabilitation_bonus = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    calculated_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        editable=False,
    )
    payment_status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING,
        db_index=True,
    )
    payment_reference = models.CharField(max_length=60, blank=True)
    payment_date = models.DateField(null=True, blank=True)
    remarks = models.TextField(blank=True)
    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='processed_compensations',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    @staticmethod
    def calculate_demo_compensation(market_value, land_type, solatium_rate=Decimal('30.00'), rehabilitation_bonus=Decimal('0.00')):
        """
        Simplified Academic Demonstration Formula:
        - Base Multiplier: 1.25x for Agricultural land, 1.00x for non-agricultural land
        - Adjusted Base = Market Value * Base Multiplier
        - Solatium = Adjusted Base * (solatium_rate / 100)
        - Total = Adjusted Base + Solatium + Rehabilitation Bonus
        NOTE: For academic demonstration only; not a statutory RFCTLARR 2013 calculation.
        """
        multiplier = Decimal('1.25') if land_type == 'AGRICULTURAL' else Decimal('1.00')
        adjusted_base = Decimal(market_value) * multiplier
        solatium = adjusted_base * (Decimal(solatium_rate) / Decimal('100'))
        total = adjusted_base + solatium + Decimal(rehabilitation_bonus or 0)
        return total.quantize(Decimal('0.01'))

    def save(self, *args, **kwargs):
        if not self.compensation_id:
            self.compensation_id = f"CMP-{uuid.uuid4().hex[:8].upper()}"
        if self.land_parcel_id:
            self.landowner = self.land_parcel.landowner
            self.project = self.land_parcel.project
            self.land_area = self.land_parcel.land_area
            if not self.market_value:
                self.market_value = self.land_parcel.estimated_market_value
            land_type = self.land_parcel.land_type
        else:
            land_type = 'AGRICULTURAL'

        self.calculated_amount = self.calculate_demo_compensation(
            market_value=self.market_value,
            land_type=land_type,
            solatium_rate=self.solatium_rate,
            rehabilitation_bonus=self.rehabilitation_bonus,
        )
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.compensation_id} - {self.land_parcel.survey_number} (₹{self.calculated_amount})"
