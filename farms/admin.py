from django.contrib import admin
from .models import Farm, FlockRecord, GradeRecord

@admin.register(Farm)
class FarmAdmin(admin.ModelAdmin):
    list_display = ('name', 'manager', 'location')

@admin.register(FlockRecord)
class FlockRecordAdmin(admin.ModelAdmin):
    list_display = ('flock_id', 'farm', 'start_date', 'strain', 'avg_weight_kg', 'corrected_fcr')
    list_filter = ('farm', 'strain')
    search_fields = ('flock_id',)

@admin.register(GradeRecord)
class GradeRecordAdmin(admin.ModelAdmin):
    list_display = ('flock', 'grade', 'bonus_amount')