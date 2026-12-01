from django.contrib import admin
from .models import Landowner, LandParcel


@admin.register(Landowner)
class LandownerAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'email', 'phone_number', 'district', 'state', 'user', 'registration_date')
    list_filter = ('district', 'state')
    search_fields = ('full_name', 'email', 'phone_number', 'district', 'address')
    readonly_fields = ('registration_date', 'created_at', 'updated_at')


@admin.register(LandParcel)
class LandParcelAdmin(admin.ModelAdmin):
    list_display = (
        'survey_number',
        'khasra_number',
        'landowner',
        'project',
        'district',
        'village',
        'land_area',
        'land_type',
        'acquisition_status',
        'estimated_market_value',
    )
    list_filter = ('acquisition_status', 'land_type', 'ownership_status', 'district', 'project')
    search_fields = ('survey_number', 'khasra_number', 'village', 'district', 'landowner__full_name')
    readonly_fields = ('created_at', 'updated_at')
