import os
from django.conf import settings
from django.core.exceptions import ValidationError


def validate_document_file(value):
    """Validate uploaded file extension and size against configured limits."""
    ext = os.path.splitext(value.name)[1].lower()
    allowed = getattr(
        settings,
        'ALLOWED_DOCUMENT_EXTENSIONS',
        ['.pdf', '.png', '.jpg', '.jpeg', '.doc', '.docx'],
    )
    if ext not in allowed:
        raise ValidationError(
            f'Unsupported file type "{ext}". Allowed types: {", ".join(allowed)}'
        )

    max_bytes = getattr(settings, 'MAX_UPLOAD_SIZE_BYTES', 5 * 1024 * 1024)
    if value.size > max_bytes:
        max_mb = getattr(settings, 'MAX_UPLOAD_SIZE_MB', 5)
        raise ValidationError(f'File size exceeds the maximum allowed limit of {max_mb} MB.')

