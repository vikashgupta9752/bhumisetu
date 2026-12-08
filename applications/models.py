import uuid
from django.conf import settings
from django.db import models
from .validators import validate_document_file


class AcquisitionApplication(models.Model):
    """Landowner acquisition application (claims, consent, objections, mutation)."""

    class ApplicationType(models.TextChoices):
        COMPENSATION_CLAIM = 'COMPENSATION_CLAIM', 'Compensation Claim'
        CONSENT_SUBMISSION = 'CONSENT_SUBMISSION', 'Consent Submission'
        OBJECTION_RESURVEY = 'OBJECTION_RESURVEY', 'Objection / Re-Survey Request'
        OWNERSHIP_MUTATION = 'OWNERSHIP_MUTATION', 'Ownership Record Update'
        REHABILITATION_BENEFIT = 'REHABILITATION_BENEFIT', 'Rehabilitation Benefit Request'

    class Status(models.TextChoices):
        SUBMITTED = 'SUBMITTED', 'Submitted'
        UNDER_REVIEW = 'UNDER_REVIEW', 'Under Review'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'
        ADDITIONAL_DOCS_REQUIRED = 'ADDITIONAL_DOCS_REQUIRED', 'Additional Documents Required'

    application_number = models.CharField(
        max_length=30,
        unique=True,
        editable=False,
    )
    landowner = models.ForeignKey(
        'land_records.Landowner',
        on_delete=models.CASCADE,
        related_name='applications',
    )
    land_parcel = models.ForeignKey(
        'land_records.LandParcel',
        on_delete=models.CASCADE,
        related_name='applications',
    )
    project = models.ForeignKey(
        'projects.AcquisitionProject',
        on_delete=models.CASCADE,
        related_name='applications',
    )
    application_type = models.CharField(
        max_length=30,
        choices=ApplicationType.choices,
        default=ApplicationType.COMPENSATION_CLAIM,
    )
    subject = models.CharField(max_length=200)
    details = models.TextField()
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.SUBMITTED,
        db_index=True,
    )
    officer_remarks = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_applications',
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.application_number:
            self.application_number = f"APP-{uuid.uuid4().hex[:8].upper()}"
        if self.land_parcel_id and not self.project_id:
            self.project = self.land_parcel.project
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.application_number} - {self.subject}"


class Document(models.Model):
    """Supporting documents uploaded by landowners or officers with strict access control."""

    class DocumentType(models.TextChoices):
        OWNERSHIP_DOC = 'OWNERSHIP_DOC', 'Land Ownership Document'
        IDENTITY_PROOF = 'IDENTITY_PROOF', 'Identity Proof'
        APPLICATION_DOC = 'APPLICATION_DOC', 'Application Document'
        SUPPORTING_EVIDENCE = 'SUPPORTING_EVIDENCE', 'Supporting Evidence'
        SURVEY_MAP = 'SURVEY_MAP', 'Survey Map / Sketch'

    title = models.CharField(max_length=150)
    document_type = models.CharField(
        max_length=25,
        choices=DocumentType.choices,
        default=DocumentType.APPLICATION_DOC,
    )
    file = models.FileField(
        upload_to='documents/%Y/%m/',
        validators=[validate_document_file],
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='uploaded_documents',
    )
    landowner = models.ForeignKey(
        'land_records.Landowner',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='documents',
    )
    land_parcel = models.ForeignKey(
        'land_records.LandParcel',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='documents',
    )
    application = models.ForeignKey(
        AcquisitionApplication,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='documents',
    )
    grievance = models.ForeignKey(
        'grievances.Grievance',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='documents',
    )
    file_size = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if self.file:
            try:
                self.file_size = self.file.size
            except (OSError, ValueError):
                pass
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} ({self.get_document_type_display()})"

    def can_user_access(self, user):
        """Authorize access only for Super Admins, relevant Officers, or the owning Landowner."""
        if not user or not user.is_authenticated:
            return False
        if user.is_super_admin:
            return True
        if self.uploaded_by_id == user.id:
            return True
        if user.is_landowner:
            return bool(self.landowner and self.landowner.user_id == user.id)
        if user.is_officer:
            if self.land_parcel and self.land_parcel.project.assigned_officer_id == user.id:
                return True
            if self.application and self.application.project.assigned_officer_id == user.id:
                return True
            if self.grievance and self.grievance.project.assigned_officer_id == user.id:
                return True
        return False
