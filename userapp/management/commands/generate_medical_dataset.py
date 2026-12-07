"""
Django Management Command: generate_medical_dataset
--------------------------------------------------
Generates a large-scale synthetic medical dataset containing 1,000+ Patient Profiles,
1,000+ Donor Records, and 50+ Hospital Nodes with realistic clinical parameters
for benchmark testing under faculty review guidelines.
"""

import random
import datetime
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from userapp.models import Hospital, Doctor, Organ, HospitalOrgan, DonationRegistration, PatientRegistration, OrganOrder
from donorapp.models import Donor, DonorProfile, OrganDonation
from patientapp.models import PatientProfile as PatientAppProfile, OrganRequest
from adminapp.models import Recipient

class Command(BaseCommand):
    help = "Generates synthetic medical dataset (1000+ Patients, 1000+ Donors, 50+ Hospitals) for allocation benchmark testing."

    def add_arguments(self, parser):
        parser.add_argument('--patients', type=int, default=1000, help='Number of synthetic patient records to generate')
        parser.add_argument('--donors', type=int, default=1000, help='Number of synthetic donor records to generate')
        parser.add_argument('--hospitals', type=int, default=35, help='Number of synthetic hospital nodes to generate')

    def handle(self, *args, **options):
        num_patients = options['patients']
        num_donors = options['donors']
        num_hospitals = options['hospitals']

        self.stdout.write(self.style.NOTICE(f"Starting medical dataset generation ({num_patients} Patients, {num_donors} Donors, {num_hospitals} Hospitals)..."))

        # Seed Organ List
        organ_names = ["Heart", "Kidney", "Liver", "Lung", "Cornea", "Pancreas"]
        organ_objs = []
        for name in organ_names:
            obj, _ = Organ.objects.get_or_create(name=name)
            organ_objs.append(obj)

        blood_groups = ["O+", "O+", "O+", "B+", "B+", "B+", "A+", "A+", "AB+", "O-", "A-", "B-", "AB-"]
        cities = ["Ahmedabad", "Surat", "Vadodara", "Rajkot", "Bhavnagar", "Jamnagar", "Anand", "Gandhinagar", "Mumbai", "Pune", "Delhi", "Bengaluru"]

        first_names = ["Rajesh", "Priya", "Amit", "Sneha", "Vikram", "Ananya", "Rahul", "Pooja", "Sanjay", "Kavita", "Ramesh", "Deepa", "Manish", "Neha", "Vijay", "Sunita", "Harsh", "Meera", "Kiran", "Divya"]
        last_names = ["Patel", "Shah", "Mehta", "Sharma", "Joshi", "Verma", "Rao", "Desai", "Trivedi", "Iyer", "Nair", "Chaudhary", "Gupta", "Kulkarni", "Solanki"]

        hospital_prefixes = ["Apex", "Sterling", "Apollo", "Lifeline", "Zydus", "Marengo", "Shalby", "Sunshine", "Care", "Kiran", "Civil", "Medanta", "Fortis", "Manipal", "Max", "Sahyadri"]
        hospital_types = ["Super Specialty Hospital", "Transplant & Medical Institute", "General Hospital", "Multispecialty Center"]

        # 1. Generate Hospitals
        self.stdout.write("Generating Hospital Nodes...")
        created_hospitals = []
        for i in range(1, num_hospitals + 1):
            h_name = f"{random.choice(hospital_prefixes)} {random.choice(hospital_types)} ({i})"
            city = random.choice(cities)
            username = f"syn_hosp_{i}_{random.randint(100, 999)}"
            user, _ = User.objects.get_or_create(username=username, defaults={'email': f'contact@{username}.org'})
            if _:
                user.set_password('Hospital123!')
                user.save()

            hosp = Hospital.objects.create(
                user=user,
                name=h_name,
                city=city,
                state="Gujarat" if city in cities[:8] else "Other State",
                address=f"{random.randint(1, 200)}, Medical Zone, {city}",
                contact_number=f"+91 79 {random.randint(2000, 9999)} {random.randint(1000, 9999)}",
                phone=f"+91 79 {random.randint(2000, 9999)} {random.randint(1000, 9999)}",
                email=f"contact@{username}.org",
                total_beds=random.randint(100, 500),
                available_beds=random.randint(20, 150),
                emergency=True,
                status='Active'
            )
            created_hospitals.append(hosp)

            # Seed Hospital Organ Inventory with stock
            for organ_obj in organ_objs:
                count = random.choice([0, 1, 2, 3, 5, 8])
                bg = random.choice(blood_groups)
                HospitalOrgan.objects.create(
                    hospital=hosp,
                    organ=organ_obj,
                    organ_name=organ_obj.name,
                    blood_group=bg,
                    quantity=count,
                    count=count
                )

        # 2. Generate Patient Profiles
        self.stdout.write(f"Generating {num_patients} Patient Records...")
        patient_conditions = [
            "End-stage renal disease (ESRD), active dialysis 3x/week.",
            "Chronic decompensated liver cirrhosis, MELD score 24.",
            "Dilated cardiomyopathy, NYHA Class IV heart failure.",
            "Bilateral pulmonary fibrosis, oxygen dependent.",
            "Corneal endothelial dystrophy, severe visual impairment.",
            "Type 1 diabetes mellitus with end-stage pancreatic insufficiency.",
            "Acute-on-chronic liver failure, high urgency allocation requested.",
            "Polycystic kidney disease, stage 5 kidney failure."
        ]

        for i in range(1, num_patients + 1):
            name = f"{random.choice(first_names)} {random.choice(last_names)}"
            city = random.choice(cities)
            bg = random.choice(blood_groups)
            organ_needed = random.choice(organ_names)
            phone = f"+91 {random.randint(70000, 99999)}{random.randint(10000, 99999)}"
            email = f"patient_{i}_{random.randint(1000,9999)}@synthetic-test.org"
            age = random.randint(12, 78)
            weight = random.randint(45, 95)
            condition = random.choice(patient_conditions)

            # Create PatientRegistration in userapp
            p_reg = PatientRegistration.objects.create(
                full_name=name,
                gender=random.choice(['Male', 'Female']),
                phone=phone,
                email=email,
                address=f"{random.randint(1, 100)}, Ring Road, {city}",
                city=city,
                pincode=f"3800{random.randint(10,99)}",
                age=age,
                organ_name=organ_needed,
                blood_group=bg,
                weight=weight,
                existing_diseases=condition,
                allergies="None" if random.random() > 0.3 else "Penicillin allergy",
                emergency_contact=f"+91 {random.randint(70000, 99999)}{random.randint(10000, 99999)}"
            )

            # Create Recipient in adminapp
            assigned_hosp = random.choice(created_hospitals)
            Recipient.objects.create(
                full_name=name,
                organ_needed=organ_needed,
                blood_group=bg,
                hospital=assigned_hosp,
                city=city,
                phone=phone,
                status=random.choice(['Active', 'Pending', 'Active'])
            )

        # 3. Generate Donor Records
        self.stdout.write(f"Generating {num_donors} Donor Records...")
        existing_count = DonationRegistration.objects.count()
        import uuid
        for i in range(1, num_donors + 1):
            name = f"{random.choice(first_names)} {random.choice(last_names)}"
            city = random.choice(cities)
            bg = random.choice(blood_groups)
            organ_donated = random.choice(organ_names)
            phone = f"+91 {random.randint(70000, 99999)}{random.randint(10000, 99999)}"
            email = f"donor_{i}_{random.randint(1000,9999)}@synthetic-test.org"
            age = random.randint(18, 62)
            weight = random.randint(50, 90)
            syn_id = f"LL-DONOR-SYN-{uuid.uuid4().hex[:6].upper()}-{existing_count + i:04d}"

            d_reg = DonationRegistration.objects.create(
                name=name,
                age=age,
                gender=random.choice(['Male', 'Female']),
                phone=phone,
                email=email,
                address=f"{random.randint(101, 300)}, Station Road, {city}",
                adhaar_number=f"{random.randint(2000, 9999)}{random.randint(1000, 9999)}{random.randint(1000, 9999)}",
                blood_group=bg,
                height=random.randint(155, 185),
                weight=weight,
                allergies="None",
                health_issues="Excellent clinical screening fitness",
                smoking_habit=random.choice(['No', 'No', 'No', 'Occasional']),
                alcohol_consumption='No',
                organ_name=organ_donated,
                city=city,
                suggested_hospital=random.choice(created_hospitals).name,
                terms_agreed=True,
                donation_id=syn_id,
                is_certificate_issued=random.choice([True, False])
            )

            # Create Donor in donorapp/adminapp
            d_obj = Donor.objects.create(
                full_name=name,
                age=age,
                gender=d_reg.gender,
                blood_group=bg,
                phone=phone,
                email=email,
                city=city,
                status='Active'
            )
            organ_model_obj = Organ.objects.filter(name=organ_donated).first()
            if organ_model_obj:
                d_obj.organs.add(organ_model_obj)

        self.stdout.write(self.style.SUCCESS(
            f"Successfully generated dataset! Created {num_hospitals} Hospitals, {num_patients} Patients, and {num_donors} Donors in database."
        ))
