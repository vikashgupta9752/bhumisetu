from django.conf import settings
from django.db import models


class StatusHistory(models.Model):
    """Immutable audit log recording status transitions across BhoomiSetu entities."""

    class EntityType(models.TextChoices):
        PROJECT = 'PROJECT', 'Acquisition Project'
        LAND_PARCEL = 'LAND_PARCEL', 'Land Parcel'
        APPLICATION = 'APPLICATION', 'Acquisition Application'
        COMPENSATION = 'COMPENSATION', 'Compensation'
        GRIEVANCE = 'GRIEVANCE', 'Grievance'

    entity_type = models.CharField(max_length=20, choices=EntityType.choices, db_index=True)
    entity_id = models.PositiveIntegerField(db_index=True)
    reference_code = models.CharField(max_length=60)
    previous_status = models.CharField(max_length=40, blank=True)
    new_status = models.CharField(max_length=40)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='status_updates',
    )
    remarks = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-timestamp']
        verbose_name_plural = 'Status histories'

    def __str__(self):
        return f"{self.entity_type} {self.reference_code}: {self.previous_status or 'NEW'} -> {self.new_status}"


class Notification(models.Model):
    """In-app notifications triggered on key workflow events and status updates."""

    class NotificationType(models.TextChoices):
        INFO = 'INFO', 'Information'
        SUCCESS = 'SUCCESS', 'Success'
        WARNING = 'WARNING', 'Warning'
        ACTION = 'ACTION', 'Action Required'

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
    )
    title = models.CharField(max_length=150)
    message = models.TextField()
    notification_type = models.CharField(
        max_length=15,
        choices=NotificationType.choices,
        default=NotificationType.INFO,
    )
    related_url = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"To {self.recipient.username}: {self.title}"
