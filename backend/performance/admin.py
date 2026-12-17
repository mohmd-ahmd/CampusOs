from django.contrib import admin
from .models import PerformanceScheme, PerformanceParameter


@admin.register(PerformanceScheme)
class PerformanceSchemeAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'department',
        'academic_year',
        'version',
        'status',
        'created_by',
    )

    list_filter = ('department', 'academic_year', 'status')
    search_fields = ('department__name', 'academic_year')


@admin.register(PerformanceParameter)
class PerformanceParameterAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'scheme',
        'name',
        'max_marks',
        'display_order',
        'is_active',
    )

    list_filter = ('is_active', 'scheme__department')
    search_fields = ('name', 'scheme__academic_year')