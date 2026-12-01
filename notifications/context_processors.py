from .models import Notification


def unread_notifications(request):
    """Provide unread notification count and recent items globally for authenticated users."""
    if request.user.is_authenticated:
        qs = Notification.objects.filter(recipient=request.user, is_read=False)
        return {
            'unread_notification_count': qs.count(),
            'recent_notifications': qs[:5],
        }
    return {
        'unread_notification_count': 0,
        'recent_notifications': [],
    }

