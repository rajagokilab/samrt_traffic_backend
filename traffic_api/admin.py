from django.contrib import admin
from .models import TrafficLog

@admin.register(TrafficLog)
class TrafficLogAdmin(admin.ModelAdmin):
    list_display = ('intersection_name', 'vehicle_count', 'is_emergency', 'timestamp')
    list_filter = ('is_emergency', 'intersection_name')
    ordering = ('-timestamp',)