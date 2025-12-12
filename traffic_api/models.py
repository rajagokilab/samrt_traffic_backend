# traffic_api/models.py
from django.db import models

class TrafficLog(models.Model):
    intersection_name = models.CharField(max_length=100)
    vehicle_count = models.IntegerField()
    timestamp = models.DateTimeField(auto_now_add=True)
    is_emergency = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.intersection_name} - {self.vehicle_count}"