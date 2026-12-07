from django.contrib import admin
from .models import DonorProfile, OrganDonation, DonorAppointment, DonorNotification, DonorAccount, DonorLoginLog

# Register your models here.
admin.site.register(DonorProfile)
admin.site.register(OrganDonation)
admin.site.register(DonorAppointment)
admin.site.register(DonorNotification)
admin.site.register(DonorAccount)
admin.site.register(DonorLoginLog)



