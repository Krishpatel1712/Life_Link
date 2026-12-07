from django.db import models

# Create your models here.
class HospitalAccount(models.Model):
    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=128)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.username

class HospitalLoginLog(models.Model):
    username = models.CharField(max_length=150)
    login_time = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=50, default='Success')

    def __str__(self):
        return f"{self.username} - {self.login_time} ({self.status})"
