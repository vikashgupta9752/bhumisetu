from django.contrib import admin
from .models import AcquisitionApplication, Document


@admin.register(AcquisitionApplication)
class AcquisitionApplicationAdmin(admin.ModelAdmin):
    list_display = (
        'application_number',
        'subject',
        'application_type',
        'landowner',
        'land_parcel',
        'project',
        'status',
        'reviewed_by',
        'created_at',
    )
    list_filter = ('status', 'application_type', 'project')
    search_fields = ('application_number', 'subject', 'landowner__full_name', 'land_parcel__survey_number')
    readonly_fields = ('application_number', 'created_at', 'updated_at', 'reviewed_at')


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'document_type', 'uploaded_by', 'landowner', 'application', 'file_size', 'created_at')
    list_filter = ('document_type',)
    search_fields = ('title', 'uploaded_by__username', 'landowner__full_name')
    readonly_fields = ('file_size', 'created_at', 'updated_at')
