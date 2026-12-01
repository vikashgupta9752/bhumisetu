from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, Department


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'ministry_or_sector', 'head_of_department', 'is_active', 'created_at')
    list_filter = ('is_active', 'ministry_or_sector')
    search_fields = ('code', 'name', 'head_of_department', 'ministry_or_sector')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'department', 'district', 'is_active')
    list_filter = ('role', 'is_active', 'is_staff', 'department')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'district', 'designation')
    readonly_fields = ('created_at', 'updated_at', 'last_login', 'date_joined')
    fieldsets = UserAdmin.fieldsets + (
        ('BhoomiSetu Role & Assignment', {
            'fields': ('role', 'department', 'designation', 'district', 'phone_number', 'created_at', 'updated_at'),
        }),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('BhoomiSetu Role & Assignment', {
            'fields': ('role', 'department', 'designation', 'district', 'phone_number'),
        }),
    )


admin.site.site_header = 'BhoomiSetu Administration Portal'
admin.site.site_title = 'BhoomiSetu Admin'
admin.site.index_title = 'National Land Acquisition & Management System (Academic Demo)'
