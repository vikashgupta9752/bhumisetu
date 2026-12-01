import uuid
from django.conf import settings
from django.db import models


class Grievance(models.Model):
    """Landowner grievance submission and officer resolution workflow."""

    class Status(models.TextChoices):
        SUBMITTED = 'SUBMITTED', 'Submitted'
        UNDER_REVIEW = 'UNDER_REVIEW', 'Under Review'
        RESOLVED = 'RESOLVED', 'Resolved'
        REJECTED = 'REJECTED', 'Rejected'

    grievance_id = models.CharField(
        max_length=30,
        unique=True,
        editable=False,
        verbose_name='Grievance ID',
    )
    landowner = models.ForeignKey(
        'land_records.Landowner',
        on_delete=models.CASCADE,
        related_name='grievances',
    )
    project = models.ForeignKey(
        'projects.AcquisitionProject',
        on_delete=models.CASCADE,
        related_name='grievances',
    )
    land_parcel = models.ForeignKey(
        'land_records.LandParcel',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='grievances',
    )
    subject = models.CharField(max_length=200)
    description = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SUBMITTED,
        db_index=True,
    )
    officer_remarks = models.TextField(blank=True)
    handled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='handled_grievances',
    )
    submission_date = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-submission_date']

    def save(self, *args, **kwargs):
        if not self.grievance_id:
            self.grievance_id = f"GRV-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.grievance_id} - {self.subject}"
