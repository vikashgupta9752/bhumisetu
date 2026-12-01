from django.contrib import admin
from .models import Grievance


@admin.register(Grievance)
class GrievanceAdmin(admin.ModelAdmin):
    list_display = ('grievance_id', 'subject', 'landowner', 'project', 'status', 'handled_by', 'submission_date')
    list_filter = ('status', 'project')
    search_fields = ('grievance_id', 'subject', 'landowner__full_name', 'description')
    readonly_fields = ('grievance_id', 'submission_date', 'created_at', 'updated_at', 'resolved_at')
