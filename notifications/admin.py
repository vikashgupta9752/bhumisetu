from django.contrib import admin
from .models import Notification, StatusHistory


@admin.register(StatusHistory)
class StatusHistoryAdmin(admin.ModelAdmin):
    list_display = ('entity_type', 'reference_code', 'previous_status', 'new_status', 'updated_by', 'timestamp')
    list_filter = ('entity_type', 'new_status')
    search_fields = ('reference_code', 'remarks', 'updated_by__username')
    readonly_fields = ('entity_type', 'entity_id', 'reference_code', 'previous_status', 'new_status', 'updated_by', 'remarks', 'timestamp')


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'recipient', 'notification_type', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read')
    search_fields = ('title', 'message', 'recipient__username')
    readonly_fields = ('created_at',)
