from django.db import models
from userapp.models import Hospital, Organ

from donorapp.models import Donor

class Recipient(models.Model):
    full_name = models.CharField(max_length=200)
    organ_needed = models.CharField(max_length=100)
    blood_group = models.CharField(max_length=10)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE)
    city = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    STATUS_CHOICES = (
        ('Active', 'Active'),
        ('Deactive', 'Deactive'),
        ('Pending', 'Pending'),
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')

    def __str__(self):
        return self.full_name

class AdminAccount(models.Model):
    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=128)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.username

class AdminNotification(models.Model):
    title = models.CharField(max_length=200)
    message = models.TextField()
    hospital_name = models.CharField(max_length=200, blank=True, null=True)
    donor_name = models.CharField(max_length=200, blank=True, null=True)
    donation_id = models.CharField(max_length=100, blank=True, null=True)
    organ_name = models.CharField(max_length=100, blank=True, null=True)
    patient_name = models.CharField(max_length=200, blank=True, null=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"


