from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class AcquisitionProject(models.Model):
    """Government land acquisition project tracked through statutory-inspired stages."""

    class Status(models.TextChoices):
        PLANNING = 'PLANNING', 'Planning'
        NOTIFICATION_ISSUED = 'NOTIFICATION_ISSUED', 'Notification Issued'
        SURVEY_IN_PROGRESS = 'SURVEY_IN_PROGRESS', 'Survey in Progress'
        OBJECTION_REVIEW = 'OBJECTION_REVIEW', 'Objection Review'
        COMPENSATION_PROCESSING = 'COMPENSATION_PROCESSING', 'Compensation Processing'
        ACQUISITION_COMPLETED = 'ACQUISITION_COMPLETED', 'Acquisition Completed'
        ON_HOLD = 'ON_HOLD', 'On Hold'

    project_code = models.CharField(
        max_length=30,
        unique=True,
        verbose_name='Project ID',
        help_text='Unique project identifier (e.g., BS-PRJ-2026-001)',
    )
    name = models.CharField(max_length=200)
    description = models.TextField()
    department = models.ForeignKey(
        'accounts.Department',
        on_delete=models.PROTECT,
        related_name='projects',
    )
    district = models.CharField(max_length=100, db_index=True)
    state = models.CharField(max_length=100)
    location = models.CharField(max_length=200)
    purpose = models.CharField(max_length=255, verbose_name='Purpose of Acquisition')
    start_date = models.DateField()
    expected_completion_date = models.DateField()
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.PLANNING,
        db_index=True,
    )
    progress_percentage = models.PositiveSmallIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text='Overall project acquisition completion percentage (0-100).',
    )
    assigned_officer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_projects',
        limit_choices_to={'role': 'OFFICER'},
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_projects',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def clean(self):
        super().clean()
        if self.start_date and self.expected_completion_date:
            if self.expected_completion_date < self.start_date:
                raise ValidationError({
                    'expected_completion_date': 'Expected completion date cannot be earlier than start date.'
                })

    def __str__(self):
        return f"{self.project_code} - {self.name}"

    @property
    def computed_parcel_progress(self):
        """Returns percentage of acquired parcels if parcels exist, else manual progress."""
        total = self.land_parcels.count()
        if total == 0:
            return self.progress_percentage
        acquired = self.land_parcels.filter(acquisition_status='ACQUIRED').count()
        return round((acquired / total) * 100)
