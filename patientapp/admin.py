from django.contrib import admin
from .models import PatientProfile, OrganRequest, PatientAppointment, PatientNotification, PatientAccount, PatientLoginLog

# Register your models here.
admin.site.register(PatientProfile)
admin.site.register(OrganRequest)
admin.site.register(PatientAppointment)
admin.site.register(PatientNotification)
admin.site.register(PatientAccount)
admin.site.register(PatientLoginLog)


