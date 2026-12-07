from django.contrib import admin
from .models import Hospital, Doctor, Organ, HospitalOrgan, DonationRegistration, DonationCertificate, PatientRegistration, OrganOrder, Appointment, ContactMessage, UserAccount, UserLoginLog, HospitalRegistrationRequest

admin.site.register(Hospital)
admin.site.register(Doctor)
admin.site.register(Organ)
admin.site.register(HospitalOrgan)
admin.site.register(DonationRegistration)
admin.site.register(DonationCertificate)
admin.site.register(PatientRegistration)
admin.site.register(HospitalRegistrationRequest)
admin.site.register(OrganOrder)

admin.site.register(Appointment)
admin.site.register(ContactMessage)
admin.site.register(UserAccount)
admin.site.register(UserLoginLog)

