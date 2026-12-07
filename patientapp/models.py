from django.db import models
from django.contrib.auth.models import User
from userapp.models import Organ, Hospital, Doctor

class PatientProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='patient_profile')
    full_name = models.CharField(max_length=200, blank=True, null=True)
    photo = models.ImageField(upload_to='patients/', blank=True, null=True)
    age = models.IntegerField(null=True, blank=True)
    gender = models.CharField(max_length=20, blank=True, null=True)
    blood_group = models.CharField(max_length=10, blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    weight = models.IntegerField(null=True, blank=True)
    city = models.CharField(max_length=100, blank=True, null=True)
    medical_history = models.TextField(blank=True, null=True)
    
    def __str__(self):
        return self.full_name or self.user.username

class OrganRequest(models.Model):
    patient = models.ForeignKey(PatientProfile, on_delete=models.CASCADE, related_name='requests')
    organ = models.ForeignKey(Organ, on_delete=models.CASCADE)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, blank=True, null=True)
    status = models.CharField(max_length=50, default='Pending') # Pending, Approved, Completed, Cancelled
    medical_conditions = models.TextField(blank=True, null=True)
    registered_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.patient.user.username} - {self.organ.name} ({self.status})"

class PatientAppointment(models.Model):
    patient = models.ForeignKey(PatientProfile, on_delete=models.CASCADE, related_name='appointments')
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE)
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, blank=True, null=True)
    date = models.DateField()
    time = models.TimeField()
    reason = models.CharField(max_length=255, default='Medical Assessment for Organ Transplant')
    status = models.CharField(max_length=50, default='Scheduled') # Scheduled, Completed, Cancelled
    
    def __str__(self):
        return f"{self.patient.user.username} at {self.hospital.name} on {self.date}"

class PatientNotification(models.Model):
    patient = models.ForeignKey(PatientProfile, on_delete=models.CASCADE, related_name='notifications')
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Notification for {self.patient.user.username} - {self.created_at}"

class PatientAccount(models.Model):
    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=128)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.username

class PatientLoginLog(models.Model):
    username = models.CharField(max_length=150)
    login_time = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=50, default='Success')

    def __str__(self):
        return f"{self.username} - {self.login_time} ({self.status})"

