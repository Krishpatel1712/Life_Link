from django.contrib import admin
from .models import HospitalAccount, HospitalLoginLog

# Register your models here.
admin.site.register(HospitalAccount)
admin.site.register(HospitalLoginLog)
