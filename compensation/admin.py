from django.contrib import admin
from .models import Compensation


@admin.register(Compensation)
class CompensationAdmin(admin.ModelAdmin):
    list_display = (
        'compensation_id',
        'land_parcel',
        'landowner',
        'project',
        'market_value',
        'calculated_amount',
        'payment_status',
        'payment_date',
    )
    list_filter = ('payment_status', 'project')
    search_fields = ('compensation_id', 'payment_reference', 'landowner__full_name', 'land_parcel__survey_number')
    readonly_fields = ('compensation_id', 'calculated_amount', 'created_at', 'updated_at')
