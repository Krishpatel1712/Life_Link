import uuid
from django.db import models
from django.contrib.auth.models import User

def generate_tracking_id():
    uid = uuid.uuid4().hex.upper()
    return f"LL-{uid[:4]}-{uid[4:8]}"

class Hospital(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, blank=True, null=True)
    image = models.ImageField(upload_to='hospitals/', blank=True, null=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100, blank=True, null=True)
    address = models.TextField()
    contact_number = models.CharField(max_length=20)  # for userapp
    phone = models.CharField(max_length=20, blank=True, null=True)  # for adminapp
    email = models.EmailField()
    website = models.URLField(blank=True, null=True)
    rating = models.DecimalField(decimal_places=1, max_digits=3, default=0.0)
    established = models.CharField(max_length=4, blank=True, null=True)
    total_beds = models.IntegerField(default=0)
    available_beds = models.IntegerField(default=0)
    emergency = models.BooleanField(default=True)
    description = models.TextField(blank=True, null=True)
    STATUS_CHOICES = (
        ('Active', 'Active'),
        ('Deactive', 'Deactive'),
        ('Pending', 'Pending'),
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')

    def save(self, *args, **kwargs):
        if not self.phone and self.contact_number:
            self.phone = self.contact_number
        elif not self.contact_number and self.phone:
            self.contact_number = self.phone
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class Doctor(models.Model):
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE)
    name = models.CharField(max_length=200)
    photo = models.ImageField(upload_to='doctors/', blank=True, null=True)
    department = models.CharField(max_length=100, blank=True, null=True)
    experience = models.IntegerField(default=0)
    qualification = models.CharField(max_length=200, blank=True, null=True)
    phone = models.CharField(max_length=20)
    email = models.EmailField()
    specialty = models.CharField(max_length=150, blank=True, null=True)

    def save(self, *args, **kwargs):
        if not self.specialty and self.department:
            self.specialty = self.department
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class Organ(models.Model):
    name = models.CharField(max_length=100, unique=True)
    organ_name = models.CharField(max_length=100, blank=True, null=True)

    def save(self, *args, **kwargs):
        if not self.organ_name and self.name:
            self.organ_name = self.name
        elif not self.name and self.organ_name:
            self.name = self.organ_name
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class HospitalOrgan(models.Model):
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE)
    organ = models.ForeignKey(Organ, on_delete=models.CASCADE, blank=True, null=True)
    organ_name = models.CharField(max_length=100, blank=True, null=True)
    blood_group = models.CharField(max_length=10, blank=True, null=True, default='All')
    quantity = models.IntegerField(default=0)
    count = models.IntegerField(default=0)
    status = models.CharField(max_length=50, default='Available')
    last_updated = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.organ and self.organ_name:
            organ_obj, created = Organ.objects.get_or_create(name=self.organ_name)
            self.organ = organ_obj
        elif self.organ and not self.organ_name:
            self.organ_name = self.organ.name
            
        if self.quantity != self.count:
            if self.quantity > 0 and self.count == 0:
                self.count = self.quantity
            else:
                self.quantity = self.count
                
        if self.quantity <= 0:
            self.status = "Out of Stock"
        elif self.quantity <= 2:
            self.status = "Low Stock"
        else:
            self.status = "Available"
            
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.hospital.name} - {self.organ_name}"

class DonationRegistration(models.Model):
    name = models.CharField(max_length=200)
    age = models.IntegerField()
    gender = models.CharField(max_length=20, default='Not Specified')
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    adhaar_number = models.CharField(max_length=20, blank=True, null=True)
    passport_photo = models.FileField(upload_to='donor_photos/', blank=True, null=True)
    blood_group = models.CharField(max_length=10)
    height = models.IntegerField(default=170)
    weight = models.IntegerField()
    allergies = models.TextField(blank=True, null=True)
    health_issues = models.TextField(blank=True, null=True)
    smoking_habit = models.CharField(max_length=10, default='No')
    alcohol_consumption = models.CharField(max_length=10, default='No')
    organ_name = models.CharField(max_length=100)
    city = models.CharField(max_length=100, blank=True, null=True)
    suggested_hospital = models.CharField(max_length=200, blank=True, null=True)
    emergency_contact_name = models.CharField(max_length=100, blank=True, null=True)
    emergency_contact_relationship = models.CharField(max_length=50, blank=True, null=True)
    emergency_contact_phone = models.CharField(max_length=20, blank=True, null=True)
    terms_agreed = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    donation_id = models.CharField(max_length=50, blank=True, null=True, unique=True)
    is_certificate_issued = models.BooleanField(default=False)
    certificate_issued_by = models.CharField(max_length=200, blank=True, null=True)
    certificate_issued_at = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return f"{self.name} - {self.organ_name} ({self.donation_id or 'Pending ID'})"

class DonationCertificate(models.Model):
    donation = models.OneToOneField(DonationRegistration, on_delete=models.CASCADE, related_name='certificate')
    certificate_number = models.CharField(max_length=50, unique=True)
    issued_by = models.CharField(max_length=200, default='LifeLink Health Network')
    issued_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Certificate {self.certificate_number} - {self.donation.name}"



class PatientRegistration(models.Model):
    id_proof = models.FileField(upload_to='patient_ids/', blank=True, null=True)
    full_name = models.CharField(max_length=200)
    gender = models.CharField(max_length=20)
    phone = models.CharField(max_length=20)
    email = models.EmailField()
    address = models.TextField()
    city = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)
    age = models.IntegerField()
    organ_name = models.CharField(max_length=100)
    blood_group = models.CharField(max_length=10)
    weight = models.IntegerField()
    existing_diseases = models.TextField(blank=True, null=True)
    allergies = models.TextField(blank=True, null=True)
    emergency_contact = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.full_name} ({self.organ_name} - {self.city})"


def generate_recipient_id():
    import random
    num = random.randint(1000, 9999)
    return f"PAT-{num}"


class OrganOrder(models.Model):
    tracking_id = models.CharField(max_length=20, default=generate_tracking_id, unique=True)
    recipient_id = models.CharField(max_length=20, default=generate_recipient_id)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE)
    receiving_hospital = models.ForeignKey(Hospital, on_delete=models.SET_NULL, null=True, blank=True, related_name='received_orders')
    organ_name = models.CharField(max_length=100)
    patient_name = models.CharField(max_length=200)
    patient_email = models.EmailField()
    patient_phone = models.CharField(max_length=20)
    patient_blood_group = models.CharField(max_length=10)
    status = models.CharField(max_length=100, default='Order Placed')
    current_location = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.tracking_id} - {self.patient_name} - {self.organ_name}"

class Appointment(models.Model):
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE)
    patient_name = models.CharField(max_length=200)
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, blank=True, null=True)
    date = models.DateField()
    time = models.TimeField()
    reason = models.CharField(max_length=255, blank=True, null=True)
    status = models.CharField(max_length=50, default='Scheduled')

    def __str__(self):
        return f"{self.patient_name} - {self.date}"

class ContactMessage(models.Model):
    name = models.CharField(max_length=200)
    email = models.EmailField()
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Message from {self.name} - {self.email}"

class UserAccount(models.Model):
    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=128)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.username

class UserLoginLog(models.Model):
    username = models.CharField(max_length=150)
    login_time = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=50, default='Success')

    def __str__(self):
        return f"{self.username} - {self.login_time} ({self.status})"

class HospitalRegistrationRequest(models.Model):
    TYPE_CHOICES = (
        ('Government', 'Government'),
        ('Private', 'Private'),
        ('Trust', 'Trust'),
        ('Multispecialty', 'Multispecialty'),
    )
    STATUS_CHOICES = (
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    )

    hospital_name = models.CharField(max_length=200)
    registration_number = models.CharField(max_length=100)
    hospital_type = models.CharField(max_length=50, choices=TYPE_CHOICES, default='Private')
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    emergency_helpline = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100, default='Gujarat')
    pincode = models.CharField(max_length=20)
    total_beds = models.IntegerField(default=50)
    icu_beds = models.IntegerField(default=10)
    has_transplant_unit = models.BooleanField(default=True)
    contact_person_name = models.CharField(max_length=100)
    contact_person_designation = models.CharField(max_length=100)
    contact_person_mobile = models.CharField(max_length=20)
    medical_license = models.FileField(upload_to='hospital_docs/licenses/', blank=True, null=True)
    tax_registration_cert = models.FileField(upload_to='hospital_docs/certs/', blank=True, null=True)
    id_proof = models.FileField(upload_to='hospital_docs/id_proofs/', blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    rejection_reason = models.TextField(blank=True, null=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.hospital_name} ({self.city}) - {self.status}"

class DoctorTestCase(models.Model):
    doctor_name = models.CharField(max_length=200, default='Dr. Clinical Evaluator')
    hospital_name = models.CharField(max_length=200, default='Apex General Hospital')
    patient_name = models.CharField(max_length=200)
    patient_age = models.IntegerField(default=40)
    patient_blood_group = models.CharField(max_length=10)
    organ_needed = models.CharField(max_length=100)
    medical_conditions = models.CharField(max_length=255, blank=True, null=True, default='Urgent transplantation required')
    patient_city = models.CharField(max_length=100, default='Ahmedabad')
    
    donor_age = models.IntegerField(default=35)
    donor_blood_group = models.CharField(max_length=10, default='O+')
    ischemia_hours = models.IntegerField(default=4)
    
    ml_outcome = models.CharField(max_length=100)
    survival_probability = models.FloatField(default=90.0)
    confidence_tier = models.CharField(max_length=100, default='High Confidence')
    mucai_score = models.FloatField(default=85.0)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.doctor_name} - {self.patient_name} ({self.organ_needed}) [{self.ml_outcome}]"



