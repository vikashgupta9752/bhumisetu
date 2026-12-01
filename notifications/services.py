from .models import Notification, StatusHistory


def log_status_change(entity_type, entity_id, reference_code, previous_status, new_status, updated_by=None, remarks=''):
    """Record an immutable status transition entry in StatusHistory."""
    return StatusHistory.objects.create(
        entity_type=entity_type,
        entity_id=entity_id,
        reference_code=reference_code,
        previous_status=previous_status or '',
        new_status=new_status,
        updated_by=updated_by,
        remarks=remarks or '',
    )


def send_notification(recipient, title, message, notification_type=Notification.NotificationType.INFO, related_url=''):
    """Create an in-app notification for an authenticated user if recipient exists."""
    if not recipient:
        return None
    return Notification.objects.create(
        recipient=recipient,
        title=title,
        message=message,
        notification_type=notification_type,
        related_url=related_url,
    )

