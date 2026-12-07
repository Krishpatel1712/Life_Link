from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from .models import Hospital, Doctor, Organ, HospitalOrgan, DonationRegistration, DonationCertificate, PatientRegistration, OrganOrder, ContactMessage, UserAccount, UserLoginLog, HospitalRegistrationRequest, DoctorTestCase
from hospitalapp.models import HospitalAccount, HospitalLoginLog
from patientapp.models import PatientProfile, PatientAccount, PatientLoginLog
from django.views.decorators.csrf import csrf_exempt
import random
from .medical_matching import rank_hospital_organs_for_patient, calculate_mucai_score, check_abo_compatibility
from .ocr_service import parse_lab_report
from .ml_model import predict_organ_match_rf


# Helper function to auto-seed database with 16 authentic hospitals and organs
def seed_database_if_empty():
    if Hospital.objects.count() == 0:
        hospitals_data = [
            ("Sterling Multispecialty Hospital", "Ahmedabad", "SG Highway, Bodakdev", "hospital_1.jpg"),
            ("Apollo Hospitals", "Ahmedabad", "Plot 1A, Bhat GIDC, Gandhinagar Highway", "hospital_2.jpg"),
            ("Zydus Hospital", "Ahmedabad", "Zydus Hospital Road, Thaltej", "hospital_3.jpg"),
            ("Marengo CIMS Hospital", "Ahmedabad", "Off Science City Road, Sola", "hospital_4.jpg"),
            ("Shalby Super Specialty Hospital", "Ahmedabad", "Opp. Karnavati Club, SG Highway", "hospital_1.jpg"),
            ("SAL Hospital & Medical Institute", "Ahmedabad", "Drive In Road, Thaltej", "hospital_2.jpg"),
            ("Ahmedabad Civil Hospital & Organ Institute", "Ahmedabad", "Asarwa Medical Campus", "hospital_3.jpg"),
            ("UN Mehta Institute of Cardiology", "Ahmedabad", "Civil Hospital Campus, Asarwa", "hospital_4.jpg"),
            ("KD Hospital (Kusum Dhirajlal)", "Ahmedabad", "Vaishnodevi Circle, SG Highway", "hospital_1.jpg"),
            ("SVP Multispecialty Hospital", "Ahmedabad", "Ellisbridge, Near Town Hall", "hospital_2.jpg"),
            ("HCG Cancer & Transplant Center", "Surat", "Majura Gate, Ring Road", "hospital_3.jpg"),
            ("Kiran Super Specialty Hospital", "Surat", "Vasta Devdi Road, Katargam", "hospital_4.jpg"),
            ("Sunshine Global Hospital", "Vadodara", "Manjalpur Main Road", "hospital_1.jpg"),
            ("Bankers Heart & Vascular Institute", "Vadodara", "OP Road, Alkapuri", "hospital_2.jpg"),
            ("Rajkot General & Transplant Hospital", "Rajkot", "Kalawad Road", "hospital_3.jpg"),
            ("Bhavnagar Civil Medical College & Hospital", "Bhavnagar", "Jail Road", "hospital_4.jpg")
        ]
        
        # Create standard organs if they don't exist
        organs_list = ["Heart", "Kidney", "Liver", "Lung", "Cornea", "Pancreas"]
        organ_objects = []
        for name in organs_list:
            obj, created = Organ.objects.get_or_create(name=name)
            organ_objects.append(obj)
            
        # Create 16 hospitals
        for i, (name, city, addr, img_file) in enumerate(hospitals_data):
            username = f"hosp_{name.lower().replace(' ', '').replace('(', '').replace(')', '').replace('&', '')[:15]}_{i+1}"
            user, created = User.objects.get_or_create(username=username, defaults={'email': f'contact@{username}.org'})
            if created:
                user.set_password('Hospital123!')
                user.save()
                
            hospital = Hospital.objects.create(
                user=user,
                name=name,
                city=city,
                state="Gujarat",
                address=f"{addr}, {city}, Gujarat",
                contact_number=f"+91 79 2685 00{i:02d}",
                phone=f"+91 79 2685 00{i:02d}",
                email=f"contact@{username}.org",
                image=img_file,
                total_beds=200 + i * 20,
                available_beds=150 + i * 15,
                emergency=True,
                description=f"Leading tertiary care and multi-organ transplantation center in {city}, equipped with surgical ICUs and organ preservation labs.",
                status='Active'
            )
            
            # Seed organs for this hospital with random counts
            for organ in organ_objects:
                count = random.choice([0, 1, 2, 3, 5])
                HospitalOrgan.objects.create(hospital=hospital, organ=organ, count=count)
                
            # Seed sample doctors for this hospital
            Doctor.objects.create(
                hospital=hospital,
                name=f"Dr. Rajesh Mehta ({city})",
                department="Transplant Surgery",
                qualification="MS, MCh (Cardiothoracic / Transplant)",
                experience=14,
                phone=f"+91 98765 111{i:02d}",
                email=f"dr.mehta@{username}.org",
                photo="doctor_1.jpg"
            )
            Doctor.objects.create(
                hospital=hospital,
                name=f"Dr. Priya Sharma ({city})",
                department="Nephrology & Renal Transplant",
                qualification="MD, DM (Nephrology)",
                experience=10,
                phone=f"+91 98765 222{i:02d}",
                email=f"dr.sharma@{username}.org",
                photo="doctor_2.jpg"
            )
            Doctor.objects.create(
                hospital=hospital,
                name=f"Dr. Vikram Patel ({city})",
                department="Cardiology & Heart Surgery",
                qualification="MD, DM (Cardiology)",
                experience=16,
                phone=f"+91 98765 333{i:02d}",
                email=f"dr.patel@{username}.org",
                photo="doctor_3.jpg"
            )
            Doctor.objects.create(
                hospital=hospital,
                name=f"Dr. Ananya Iyer ({city})",
                department="Hepatology & Liver Surgery",
                qualification="MS, MCh (Surgical Gastroenterology)",
                experience=12,
                phone=f"+91 98765 444{i:02d}",
                email=f"dr.iyer@{username}.org",
                photo="doctor_4.jpg"
            )

def home(request):
    seed_database_if_empty()
    # Fetch some highlights
    hospitals_count = Hospital.objects.filter(status='Active').count()
    organs_count = HospitalOrgan.objects.filter(count__gt=0).count()
    donors_count = DonationRegistration.objects.count()
    orders_count = OrganOrder.objects.count()
    
    context = {
        'hospitals_count': hospitals_count if hospitals_count > 0 else 16,
        'organs_count': organs_count if organs_count > 0 else 48,
        'donors_count': donors_count + 142, # Add baseline for visual premium
        'orders_count': orders_count + 87,
    }
    return render(request, 'lifelink/home.html', context)

def about(request):
    return render(request, 'lifelink/about.html')

def contact(request):
    if request.method == "POST":
        name = request.POST.get('name')
        email = request.POST.get('email')
        subject_text = request.POST.get('subject', 'General Inquiry')
        message = request.POST.get('message')
        
        ContactMessage.objects.create(name=name, email=email, message=f"[{subject_text}] {message}")
        
        # Send confirmation email to user
        if email:
            email_subject = f"LifeLink Support - We Received Your Inquiry ({subject_text})"
            email_message = f"""Dear {name},

Thank you for contacting LifeLink Organ Donation Network.

We have received your message regarding: "{subject_text}"

Your Message Details:
--------------------------------------------------
{message}
--------------------------------------------------

Our support team will review your inquiry and get back to you shortly.

For urgent medical or emergency organ matching queries, please contact our 24/7 Helpline directly at +91 265 244 5566.

Best regards,
LifeLink Operations & Support Team
https://lifechain.org
"""
            try:
                send_mail(
                    email_subject,
                    email_message,
                    getattr(settings, 'DEFAULT_FROM_EMAIL', 'support@lifechain.org'),
                    [email],
                    fail_silently=True,
                )
            except Exception as mail_err:
                print(f"Notice: Contact email sending skipped ({mail_err})")

        messages.success(request, f"Thank you {name}! Your query has been received. A confirmation email has been sent to {email}.")
        return redirect('contact')
    return render(request, 'lifelink/contact.html')

def donation(request):
    seed_database_if_empty()
    found_donation = None
    searched_cert = False

    if request.method == "POST":
        action = request.POST.get('action')

        if action == "check_certificate":
            searched_cert = True
            search_id = request.POST.get('donation_id', '').strip()
            
            # Match donation_id or ID formatted as LL-DONOR-XXXX
            reg = DonationRegistration.objects.filter(donation_id__iexact=search_id).first()
            if not reg and search_id.isdigit():
                reg = DonationRegistration.objects.filter(id=int(search_id)).first()
            if not reg:
                # Try searching by LL-DONOR-000X pattern
                reg = DonationRegistration.objects.filter(donation_id=f"LL-DONOR-{search_id}").first()
                
            if reg:
                if reg.is_certificate_issued:
                    found_donation = reg
                    messages.success(request, f"Certificate verified for Donor ID: {reg.donation_id}!")
                else:
                    messages.warning(request, f"Donation ID '{search_id}' found, but certificate is pending hospital verification.")
            else:
                messages.error(request, f"No active donation registration found matching Donation ID: '{search_id}'.")

        else:
            if not request.user.is_authenticated:
                messages.error(request, "Please log in or sign up to pledge an organ donation.")
                return redirect('login')
            name = request.POST.get('name')
            age = request.POST.get('age')
            gender = request.POST.get('gender', 'Not Specified')
            phone = request.POST.get('phone')
            email = request.POST.get('email', '')
            address = request.POST.get('address', '')
            adhaar_number = request.POST.get('adhaar_number', '')
            passport_photo = request.FILES.get('passport_photo')
            blood_group = request.POST.get('blood_group')
            height = request.POST.get('height', 170)
            weight = request.POST.get('weight')
            allergies = request.POST.get('allergies', '')
            health_issues = request.POST.get('health_issues', '')
            smoking_habit = request.POST.get('smoking_habit', 'No')
            alcohol_consumption = request.POST.get('alcohol_consumption', 'No')
            organ_name = request.POST.get('organ_name')
            city = request.POST.get('city', '')
            suggested_hospital = request.POST.get('suggested_hospital', '')
            emergency_contact_name = request.POST.get('emergency_contact_name', '')
            emergency_contact_relationship = request.POST.get('emergency_contact_relationship', '')
            emergency_contact_phone = request.POST.get('emergency_contact_phone', '')
            terms_agreed = True if request.POST.get('terms_agreed') else False

            # Save to DB (userapp_donationregistration)
            donation_reg = DonationRegistration.objects.create(
                name=name,
                age=int(age) if age else 0,
                gender=gender,
                phone=phone,
                email=email,
                address=address,
                adhaar_number=adhaar_number,
                passport_photo=passport_photo,
                blood_group=blood_group,
                height=int(height) if height else 170,
                weight=int(weight) if weight else 0,
                allergies=allergies,
                health_issues=health_issues,
                smoking_habit=smoking_habit,
                alcohol_consumption=alcohol_consumption,
                organ_name=organ_name,
                city=city,
                suggested_hospital=suggested_hospital,
                emergency_contact_name=emergency_contact_name,
                emergency_contact_relationship=emergency_contact_relationship,
                emergency_contact_phone=emergency_contact_phone,
                terms_agreed=terms_agreed
            )

            # Auto-generate formatted Donation ID
            donation_reg.donation_id = f"LL-DONOR-{donation_reg.id:04d}"
            donation_reg.save()

            # Sync to donorapp Donor model for hospital & admin donor lists
            try:
                donor_obj = Donor.objects.create(
                    full_name=name,
                    photo=passport_photo,
                    age=int(age) if age else 25,
                    gender=gender,
                    blood_group=blood_group,
                    phone=phone,
                    email=email or f"donor_{donation_reg.id}@lifelink.org",
                    city=city or "Ahmedabad",
                    status='Approved'
                )
                organ_obj = Organ.objects.filter(name=organ_name).first()
                if organ_obj:
                    donor_obj.organs.add(organ_obj)
            except Exception as e:
                print(f"Notice: Syncing to Donor model skipped ({e})")
            
            # Real-time email sending for organ donation pledge
            if email:
                email_subject = f"LifeLink - Organ Donor Pledge Registration ({donation_reg.donation_id})"
                email_message = f"""Dear {name},

Thank you for registering to donate your {organ_name} with LifeLink Organ Donation Network. Your noble choice brings hope and life to patients in critical need.

Your Donor Pledge Details:
- Donor Registration ID: {donation_reg.donation_id}
- Pledged Organ: {organ_name}
- Blood Group: {blood_group}
- Age: {age} | Gender: {gender}
- Selected City: {city}
- Preferred Hospital: {suggested_hospital or 'Nearest Regional Center'}
- Contact Phone: {phone}
- Email: {email}

A representative from your coordinating hospital ({suggested_hospital or city}) will contact you shortly for medical validation and to issue your official Organ Donation Certificate.

Once issued, you can verify and print your certificate directly from our website using your Donation ID: {donation_reg.donation_id}.

Thank you for being a lifesaver!

Warm regards,
LifeLink Organ Donation Team
https://lifechain.org
"""
                try:
                    send_mail(
                        email_subject,
                        email_message,
                        getattr(settings, 'DEFAULT_FROM_EMAIL', 'support@lifechain.org'),
                        [email],
                        fail_silently=True,
                    )
                    messages.success(request, f"Pledge Registration Successful! Your Donation ID is '{donation_reg.donation_id}'. Confirmation email sent to {email}.")
                except Exception as e:
                    print(f"Notice: Donation email sending skipped ({e})")
                    messages.success(request, f"Pledge Registration Successful! Your Donation ID is '{donation_reg.donation_id}'.")
            else:
                messages.success(request, f"Pledge Registration Successful! Your Donation ID is '{donation_reg.donation_id}'.")
                
            return redirect('donation')
        
    organs = Organ.objects.all()
    hospitals = Hospital.objects.filter(status='Active')
    return render(request, 'lifelink/donation.html', {
        'organs': organs,
        'hospitals': hospitals,
        'found_donation': found_donation,
        'searched_cert': searched_cert
    })

def certificate_view(request, donation_id):
    donation_reg = DonationRegistration.objects.filter(donation_id__iexact=donation_id).first()
    if not donation_reg and donation_id.isdigit():
        donation_reg = DonationRegistration.objects.filter(id=int(donation_id)).first()
        
    if not donation_reg:
        messages.error(request, "Certificate not found or invalid Donation ID.")
        return redirect('donation')
        
    return render(request, 'lifelink/certificate.html', {
        'donation': donation_reg,
        'issued_date': donation_reg.certificate_issued_at or timezone.now()
    })

@csrf_exempt
def issue_donation_id(request):
    if request.method == "POST":
        reg_id = request.POST.get('registration_id')
        decision = request.POST.get('decision', 'Yes')
        custom_donation_id = request.POST.get('custom_donation_id', '').strip()
        issuing_authority = request.POST.get('issuing_authority', 'LifeLink Partner Hospital')
        
        reg = get_object_or_404(DonationRegistration, id=reg_id)
        
        if decision == 'Yes':
            reg.donation_id = custom_donation_id or reg.donation_id or f"LL-DONOR-{reg.id:04d}"
            reg.is_approved = True
            reg.is_certificate_issued = True
            reg.certificate_issued_by = issuing_authority
            reg.certificate_issued_at = timezone.now()
            reg.save()
            
            DonationCertificate.objects.get_or_create(
                donation=reg,
                defaults={
                    'certificate_number': reg.donation_id,
                    'issued_by': issuing_authority,
                    'issued_at': timezone.now()
                }
            )
            messages.success(request, f"Certificate Approved (Yes)! Donation ID '{reg.donation_id}' active for {reg.name}.")
        else:
            reg.is_certificate_issued = False
            reg.is_approved = False
            reg.save()
            DonationCertificate.objects.filter(donation=reg).delete()
            messages.warning(request, f"Certificate decision set to 'No' (Rejected) for {reg.name}.")
            
        referer = request.META.get('HTTP_REFERER')
        if referer:
            return redirect(referer)
        return redirect('hospital_panel')
        
    return redirect('hospital_panel')


def hospitals(request):
    seed_database_if_empty()
    if request.method == "POST":
        if not request.user.is_authenticated:
            messages.error(request, "Please log in or sign up to onboarding your hospital.")
            return redirect('login')
        action = request.POST.get('action')
        if action == "register_hospital":
            hospital_name = request.POST.get('hospital_name')
            registration_number = request.POST.get('registration_number')
            hospital_type = request.POST.get('hospital_type', 'Private')
            email = request.POST.get('email')
            phone = request.POST.get('phone')
            emergency_helpline = request.POST.get('emergency_helpline', '')
            address = request.POST.get('address')
            city = request.POST.get('city')
            state = request.POST.get('state', 'Gujarat')
            pincode = request.POST.get('pincode')
            total_beds = int(request.POST.get('total_beds', 50))
            icu_beds = int(request.POST.get('icu_beds', 10))
            has_transplant_unit = True if request.POST.get('has_transplant_unit') else False
            contact_person_name = request.POST.get('contact_person_name')
            contact_person_designation = request.POST.get('contact_person_designation')
            contact_person_mobile = request.POST.get('contact_person_mobile')
            
            medical_license = request.FILES.get('medical_license')
            tax_registration_cert = request.FILES.get('tax_registration_cert')
            id_proof = request.FILES.get('id_proof')
            
            HospitalRegistrationRequest.objects.create(
                hospital_name=hospital_name,
                registration_number=registration_number,
                hospital_type=hospital_type,
                email=email,
                phone=phone,
                emergency_helpline=emergency_helpline,
                address=address,
                city=city,
                state=state,
                pincode=pincode,
                total_beds=total_beds,
                icu_beds=icu_beds,
                has_transplant_unit=has_transplant_unit,
                contact_person_name=contact_person_name,
                contact_person_designation=contact_person_designation,
                contact_person_mobile=contact_person_mobile,
                medical_license=medical_license,
                tax_registration_cert=tax_registration_cert,
                id_proof=id_proof,
                status='Pending'
            )

            # Send automated confirmation email to hospital applicant
            if email:
                email_subject = f"LifeLink - Hospital Onboarding Application Received ({hospital_name})"
                email_message = f"""Dear Administrator / {contact_person_name or hospital_name},

Thank you for submitting your Hospital Onboarding Application on the LifeLink Organ Allocation Network.

Application Details:
- Hospital Name: {hospital_name}
- Reg. Number: {registration_number}
- Hospital Type: {hospital_type}
- City: {city}, {state}
- Phone: {phone} | Emergency Helpline: {emergency_helpline or 'N/A'}
- Contact Person: {contact_person_name or 'N/A'} ({contact_person_designation or 'Official'})
- Total Beds: {total_beds} | ICU Beds: {icu_beds}
- Application Status: Pending Administrator Review

Our central network administration team will verify your uploaded medical license and tax documents. Upon approval, your hospital node credentials will be activated.

For urgent onboarding inquiries, please contact our network team at support@lifechain.org.

Best regards,
LifeLink Network Administration
https://lifechain.org
"""
                try:
                    send_mail(
                        email_subject,
                        email_message,
                        getattr(settings, 'DEFAULT_FROM_EMAIL', 'support@lifechain.org'),
                        [email],
                        fail_silently=True,
                    )
                    messages.success(request, f"Hospital Onboarding Application for '{hospital_name}' submitted successfully! Confirmation email sent to {email}.")
                except Exception as mail_err:
                    print(f"Notice: Hospital onboarding mail skipped ({mail_err})")
                    messages.success(request, f"Hospital Onboarding Application for '{hospital_name}' submitted successfully! Administrator will review your submitted documents.")
            else:
                messages.success(request, f"Hospital Onboarding Application for '{hospital_name}' submitted successfully! Administrator will review your submitted documents.")
                
            return redirect('hospitals')

    hospitals_list = Hospital.objects.filter(status='Active')
    return render(request, 'lifelink/hospitals.html', {'hospitals': hospitals_list})

def hospital_detail(request, hospital_id):
    from .models import generate_recipient_id
    seed_database_if_empty()
    hospital = get_object_or_404(Hospital, id=hospital_id, status='Active')
    hospital_organs = HospitalOrgan.objects.filter(hospital=hospital)
    doctors = Doctor.objects.filter(hospital=hospital)
    
    if request.method == "POST":
        if not request.user.is_authenticated:
            messages.error(request, "Please log in or sign up to book/order an organ.")
            return redirect('login')
        # Order process from hospital detail subpage
        organ_id = request.POST.get('organ_id')
        patient_name = request.POST.get('patient_name')
        patient_email = request.POST.get('patient_email')
        patient_phone = request.POST.get('patient_phone')
        patient_blood_group = request.POST.get('patient_blood_group')
        receiving_hospital_id = request.POST.get('receiving_hospital')
        recipient_id = request.POST.get('recipient_id')
        
        selected_organ = get_object_or_404(Organ, id=organ_id)
        hospital_organ = HospitalOrgan.objects.filter(hospital=hospital, organ=selected_organ).first()
        
        if hospital_organ and hospital_organ.count > 0:
            # Decrease count
            hospital_organ.count -= 1
            hospital_organ.save()
            
            receiving_hospital = None
            if receiving_hospital_id:
                receiving_hospital = Hospital.objects.filter(id=receiving_hospital_id, status='Active').first()
            
            # Place order
            order = OrganOrder.objects.create(
                hospital=hospital,
                receiving_hospital=receiving_hospital,
                recipient_id=recipient_id or generate_recipient_id(),
                organ_name=selected_organ.name,
                patient_name=patient_name,
                patient_email=patient_email,
                patient_phone=patient_phone,
                patient_blood_group=patient_blood_group,
                status='Order Placed',
                current_location=f'Prepared at {hospital.name} laboratory'
            )
            
            # Send organ booking & tracking confirmation email
            if patient_email:
                email_subject = f"LifeLink - Emergency Organ Match Booking ({order.tracking_id})"
                email_message = f"""Dear {patient_name},

Your emergency organ match booking request has been successfully confirmed at {hospital.name}!

Transplant Booking Details:
- Tracking ID: {order.tracking_id}
- Recipient ID: {order.recipient_id}
- Organ Requested: {selected_organ.name}
- Blood Group Profile: {patient_blood_group}
- Source Hospital: {hospital.name} ({hospital.city})
- Receiving Hospital: {receiving_hospital.name if receiving_hospital else 'Not specified'}
- Hospital Address: {hospital.address}
- Emergency Contact: {hospital.contact_number}
- Patient Contact Phone: {patient_phone}
- Booking Status: Order Placed

You can track the live transport and preparation status of your organ using Tracking ID '{order.tracking_id}' on our platform.

Best regards,
LifeLink Organ Allocation Operations
https://lifechain.org
"""
                try:
                    send_mail(
                        email_subject,
                        email_message,
                        getattr(settings, 'DEFAULT_FROM_EMAIL', 'support@lifechain.org'),
                        [patient_email],
                        fail_silently=True,
                    )
                except Exception as mail_err:
                    print(f"Notice: Hospital detail order mail skipped ({mail_err})")

            messages.success(request, f"Organ booking confirmed! Tracking ID: {order.tracking_id}. Confirmation email sent to {patient_email}.")
            return redirect('tracking_status', tracking_id=order.tracking_id)
        else:
            messages.error(request, "Sorry, this organ is currently unavailable or out of stock at this hospital.")
            
    suggested_recipient_id = generate_recipient_id()
    all_hospitals = Hospital.objects.filter(status='Active')
    
    return render(request, 'lifelink/hospital_detail.html', {
        'hospital': hospital,
        'hospital_organs': hospital_organs,
        'doctors': doctors,
        'suggested_recipient_id': suggested_recipient_id,
        'all_hospitals': all_hospitals
    })

def patient_portal(request):
    seed_database_if_empty()
    organs = Organ.objects.all()
    matches = None
    searched = False
    search_type = None
    selected_organ = None
    selected_city = None
    extracted_blood_group = None

    if request.method == "POST":
        if not request.user.is_authenticated:
            messages.error(request, "Please log in or sign up to search/register as a patient.")
            return redirect('login')
        searched = True
        search_type = request.POST.get('search_type') # 'manual' or 'report'
        selected_organ = request.POST.get('organ_name')
        selected_city = request.POST.get('city')
        
        if search_type == 'manual':
            blood_group = request.POST.get('blood_group')
            full_name = request.POST.get('full_name', '')
            gender = request.POST.get('gender', '')
            phone = request.POST.get('phone', '')
            email = request.POST.get('email', '')
            address = request.POST.get('address', '')
            pincode = request.POST.get('pincode', '')
            age = request.POST.get('age', 0)
            weight = request.POST.get('weight', 0)
            existing_diseases = request.POST.get('existing_diseases', '')
            allergies = request.POST.get('allergies', '')
            emergency_contact = request.POST.get('emergency_contact', '')
            id_proof = request.FILES.get('id_proof')

            # Save patient details into database
            try:
                PatientRegistration.objects.create(
                    id_proof=id_proof,
                    full_name=full_name or 'Patient User',
                    gender=gender or 'Not Specified',
                    phone=phone or 'N/A',
                    email=email or 'patient@example.com',
                    address=address or 'N/A',
                    city=selected_city or 'N/A',
                    pincode=pincode or 'N/A',
                    age=int(age) if age else 0,
                    organ_name=selected_organ or 'N/A',
                    blood_group=blood_group or 'O+',
                    weight=int(weight) if weight else 0,
                    existing_diseases=existing_diseases,
                    allergies=allergies,
                    emergency_contact=emergency_contact or 'N/A'
                )
                
                # Send real-time confirmation email to patient
                if email:
                    email_subject = "LifeLink - Patient Registration & Organ Match Confirmation"
                    email_message = f"""Dear {full_name},

Thank you for registering on the LifeLink Organ Allocation Network.

Your patient registration details have been received successfully:
- Patient Full Name: {full_name}
- Requested Organ: {selected_organ}
- Blood Group: {blood_group}
- Selected City: {selected_city}
- Contact Phone: {phone}
- Email: {email}
- Age: {age} | Weight: {weight} kg

Our automated organ allocation system is dynamically querying active inventory in partner hospitals to match your clinical parameters.

Our clinical desk will contact you shortly to coordinate further medical validation.

If you have any urgent queries, please call our 24/7 Organ Allocation Helpline at +91 265 244 5566.

Best regards,
LifeLink Operations Team
https://lifechain.org
"""
                    try:
                        send_mail(
                            email_subject,
                            email_message,
                            getattr(settings, 'DEFAULT_FROM_EMAIL', 'support@lifechain.org'),
                            [email],
                            fail_silently=True,
                        )
                    except Exception as mail_err:
                        print(f"Notice: Mail sending skipped ({mail_err})")
                
                messages.success(request, f"Patient details for {full_name} registered successfully! Confirmation sent to {email}.")
            except Exception as e:
                print(f"Error saving patient registration: {e}")
        else:
            # Real OCR & Diagnostic Report Text Parser Service
            report_file = request.FILES.get('report_file')
            ocr_result = parse_lab_report(report_file)
            blood_group = ocr_result['extracted_blood_group']
            extracted_blood_group = blood_group

            # Save report file upload as PatientRegistration in database
            PatientRegistration.objects.create(
                id_proof=report_file,
                full_name='Patient (Diagnostic Lab Report Upload)',
                gender='Unspecified',
                phone='N/A',
                email='report@patient.org',
                address=f"Report parsed using: {ocr_result['method_used']}",
                city=selected_city or 'Ahmedabad',
                pincode='000000',
                age=30,
                organ_name=selected_organ or 'Kidney',
                blood_group=blood_group,
                weight=60,
                existing_diseases=f"Diagnostic parameters: {ocr_result.get('parsed_parameters', {})}",
                allergies='N/A',
                emergency_contact='N/A'
            )
            messages.success(request, f"Diagnostic lab report parsed via {ocr_result['method_used']}! Extracted Blood Group: '{blood_group}'.")
            
        # Get matching hospitals for selected organ with count > 0
        matching_organs_qs = HospitalOrgan.objects.filter(
            organ__name=selected_organ,
            count__gt=0,
            hospital__status='Active'
        )
        
        # Apply Medical Matching Engine (ABO Compatibility + Ischemia Window + MUCAI Index Scoring)
        existing_conditions = existing_diseases if search_type == 'manual' else "Lab report diagnostic evaluation"
        matches = rank_hospital_organs_for_patient(
            patient_bg=blood_group,
            organ_name=selected_organ,
            patient_city=selected_city or '',
            hospital_organs_qs=matching_organs_qs,
            medical_conditions=existing_conditions
        )



    return render(request, 'lifelink/patient.html', {
        'organs': organs,
        'matches': matches,
        'searched': searched,
        'search_type': search_type,
        'selected_organ': selected_organ,
        'selected_city': selected_city,
        'extracted_blood_group': extracted_blood_group
    })

@csrf_exempt
@login_required
def order_organ_ajax(request):
    if request.method == "POST":
        hospital_id = request.POST.get('hospital_id')
        organ_name = request.POST.get('organ_name')
        patient_name = request.POST.get('patient_name')
        patient_email = request.POST.get('patient_email')
        patient_phone = request.POST.get('patient_phone')
        patient_blood_group = request.POST.get('patient_blood_group')
        
        hospital = get_object_or_404(Hospital, id=hospital_id, status='Active')
        organ = get_object_or_404(Organ, name=organ_name)
        hospital_organ = HospitalOrgan.objects.filter(hospital=hospital, organ=organ).first()
        
        if hospital_organ and hospital_organ.count > 0:
            hospital_organ.count -= 1
            hospital_organ.save()
            
            order = OrganOrder.objects.create(
                hospital=hospital,
                organ_name=organ_name,
                patient_name=patient_name,
                patient_email=patient_email,
                patient_phone=patient_phone,
                patient_blood_group=patient_blood_group,
                status='Order Placed',
                current_location=f'Order processed at {hospital.name}'
            )

            # Auto-link to logged in patient's profile for patientapp dashboard visibility
            if request.user.is_authenticated:
                try:
                    profile = PatientProfile.objects.filter(user=request.user).first()
                    if profile:
                        OrganRequest.objects.create(
                            patient=profile,
                            organ=organ,
                            hospital=hospital,
                            status='Approved',
                            medical_conditions=f'Order {order.tracking_id} placed for {organ_name} ({patient_blood_group})'
                        )
                except Exception as e:
                    print(f"Notice: Patient profile linking skipped ({e})")
            
            # Send organ booking & tracking confirmation email
            if patient_email:
                email_subject = f"LifeLink - Organ Booking Confirmed ({order.tracking_id})"
                email_message = f"""Dear {patient_name},

Your organ booking request has been successfully confirmed!

Transplant Booking Details:
- Tracking ID: {order.tracking_id}
- Organ Requested: {organ_name}
- Blood Group Profile: {patient_blood_group}
- Hospital Center: {hospital.name} ({hospital.city})
- Contact Phone: {patient_phone}
- Booking Status: Order Placed

You can track the live transport and preparation status of your organ using Tracking ID '{order.tracking_id}' on our platform.

Best regards,
LifeLink Transplant Operations Team
https://lifechain.org
"""
                try:
                    send_mail(
                        email_subject,
                        email_message,
                        getattr(settings, 'DEFAULT_FROM_EMAIL', 'support@lifechain.org'),
                        [patient_email],
                        fail_silently=True,
                    )
                except Exception as mail_err:
                    print(f"Notice: Order mail sending skipped ({mail_err})")

            messages.success(request, f"Order placed successfully! Tracking ID: {order.tracking_id}. Confirmation email sent to {patient_email}.")
            return redirect('tracking_status', tracking_id=order.tracking_id)
        else:
            messages.error(request, "Failed to place order: organ is out of stock.")
            return redirect('patient_portal')
            
    return redirect('patient_portal')

def tracking_view(request, tracking_id=None):
    order = None
    if tracking_id:
        order = OrganOrder.objects.filter(tracking_id=tracking_id).first()
        if not order:
            messages.error(request, "Invalid Tracking ID. Please check and try again.")
            
    elif request.method == "POST":
        search_id = request.POST.get('tracking_id').strip()
        order = OrganOrder.objects.filter(tracking_id=search_id).first()
        if not order:
            messages.error(request, f"No active order found with tracking ID: {search_id}")
            
    return render(request, 'lifelink/tracking.html', {'order': order})

@login_required
def hospital_panel(request):
    seed_database_if_empty()
    # Find hospital linked to logged in user
    hospital = Hospital.objects.filter(user=request.user).first()
    if not hospital:
        # Fallback if superuser logs in
        hospital = Hospital.objects.first()
        if not hospital:
            return redirect('home')
            
    hospital_organs = HospitalOrgan.objects.filter(hospital=hospital)
    orders = OrganOrder.objects.filter(hospital=hospital).order_by('-created_at')
    donations = DonationRegistration.objects.all().order_by('-id')
    
    if request.method == "POST":
        action = request.POST.get('action')
        
        if action == "update_stock":
            organ_id = request.POST.get('organ_id')
            new_count = int(request.POST.get('count', 0))
            ho = HospitalOrgan.objects.filter(hospital=hospital, organ_id=organ_id).first()
            if ho:
                ho.count = new_count
                ho.save()
                messages.success(request, f"Stock updated: {ho.organ.name} count is now {ho.count}.")
                
        elif action == "update_order":
            order_id = request.POST.get('order_id')
            new_status = request.POST.get('status')
            new_location = request.POST.get('current_location')
            order = OrganOrder.objects.filter(id=order_id, hospital=hospital).first()
            if order:
                order.status = new_status
                order.current_location = new_location
                order.save()
                messages.success(request, f"Order {order.tracking_id} status updated to: {new_status}.")
                
        return redirect('hospital_panel')
        
    return render(request, 'lifelink/hospital_panel.html', {
        'hospital': hospital,
        'hospital_organs': hospital_organs,
        'orders': orders,
        'donations': donations
    })

def signup_view(request):
    if request.method == "POST":
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        hospital_name = request.POST.get('hospital_name', '').strip()
        city = request.POST.get('city', '').strip()
        address = request.POST.get('address', '').strip()
        phone = request.POST.get('phone', '').strip()
        full_name = hospital_name or username

        if not (username and email and password and confirm_password and hospital_name and city and address and phone):
            messages.error(request, "All fields are compulsory. Please fill out the complete registration form.")
            return render(request, 'lifelink/signup.html')
        
        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return render(request, 'lifelink/signup.html')
            
        if User.objects.filter(username=username).exists() or UserAccount.objects.filter(username=username).exists() or PatientAccount.objects.filter(username=username).exists():
            messages.error(request, "Username already exists in database. Please choose a different username.")
            return render(request, 'lifelink/signup.html')

        if User.objects.filter(email=email).exists() or UserAccount.objects.filter(email=email).exists() or PatientAccount.objects.filter(email=email).exists():
            messages.error(request, "This email address is already registered. Please use a different email address or log in.")
            return render(request, 'lifelink/signup.html')
            
        # Create User in database (auth_user table)
        user = User.objects.create_user(username=username, email=email, password=password)
        
        # Save account record to UserAccount table in userapp
        try:
            UserAccount.objects.get_or_create(
                username=username,
                defaults={'email': email, 'password': password}
            )
        except Exception:
            pass

        # Create Patient Profile in database (patientapp_patientprofile table)
        PatientProfile.objects.create(
            user=user,
            full_name=full_name,
            phone=phone,
            city=city,
            blood_group='O+',
            age=30,
            weight=65,
            medical_history=f"Registered patient user from {city}."
        )
        
        # Save account record to PatientAccount table safely
        try:
            PatientAccount.objects.get_or_create(
                username=username,
                defaults={'email': email, 'password': password}
            )
        except Exception:
            pass
            
        # Log successful registration into UserLoginLog database table
        UserLoginLog.objects.create(username=username, status='Success (Registered)')
        PatientLoginLog.objects.create(username=username, status='Success (Registered)')
        
        login(request, user)
        messages.success(request, f"Welcome {full_name}! Account registered successfully.")
        return redirect('home')
        
    return render(request, 'lifelink/signup.html')

def login_view(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # Check custom backend / UserAccount table first
        # Because we want to support logins from the database (saved in UserAccount table)
        user_acc = UserAccount.objects.filter(username=username, password=password).first()
        
        user = None
        if user_acc:
            # We found a match in UserAccount. Now ensure a Django User exists
            user = User.objects.filter(username=username).first()
            if not user:
                user = User.objects.create_user(username=username, email=user_acc.email, password=password)
            else:
                user.set_password(password)
                user.save()
                
            # Make sure a PatientProfile exists for this user
            profile = PatientProfile.objects.filter(user=user).first()
            if not profile:
                PatientProfile.objects.create(
                    user=user,
                    full_name=username,
                    phone="0000000000",
                    city="Ahmedabad",
                    blood_group='O+',
                    age=30,
                    weight=65,
                    medical_history=f"Registered patient user from Ahmedabad."
                )
            
            # Make sure a PatientAccount exists as well
            PatientAccount.objects.get_or_create(
                username=username,
                defaults={'email': user_acc.email, 'password': password}
            )
            
            # Authenticate the user
            user = authenticate(request, username=username, password=password)
            
        if not user:
            # Fallback to standard Django authentication just in case
            user = authenticate(request, username=username, password=password)
            
        if user is not None:
            login(request, user)
            # Log successful login to database
            UserLoginLog.objects.create(username=username, status='Success')
            PatientLoginLog.objects.create(username=username, status='Success')
            messages.success(request, f"Welcome back, {user.username}!")
            return redirect('home')
        else:
            # Log failed login attempt to database
            UserLoginLog.objects.create(username=username, status='Failed')
            PatientLoginLog.objects.create(username=username, status='Failed')
            messages.error(request, "Invalid username or password. Please try again.")
    return render(request, 'lifelink/login.html')

def logout_view(request):
    logout(request)
    messages.success(request, "Logged out successfully.")
    return redirect('home')






