from django.contrib import admin
from .models import Donor, Recipient, AdminAccount, AdminNotification

# Register your models here.
admin.site.register(Donor)
admin.site.register(Recipient)
admin.site.register(AdminAccount)
admin.site.register(AdminNotification)

