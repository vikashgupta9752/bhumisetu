from django.contrib import admin
from .models import AcquisitionProject


@admin.register(AcquisitionProject)
class AcquisitionProjectAdmin(admin.ModelAdmin):
    list_display = (
        'project_code',
        'name',
        'department',
        'district',
        'state',
        'status',
        'progress_percentage',
        'assigned_officer',
        'start_date',
    )
    list_filter = ('status', 'department', 'district', 'state')
    search_fields = ('project_code', 'name', 'district', 'location', 'purpose')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'start_date'
