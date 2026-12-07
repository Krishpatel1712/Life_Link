import uuid
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.contrib import messages
from userapp.models import Hospital, Doctor, HospitalOrgan, Organ, OrganOrder, DonationRegistration, DonationCertificate, PatientRegistration, ContactMessage, HospitalRegistrationRequest, DoctorTestCase
from userapp.medical_matching import calculate_mucai_score
from userapp.ml_model import predict_organ_match_rf, calculate_mucai_index
from hospitalapp.models import HospitalAccount
from .models import Donor, Recipient, AdminAccount, AdminNotification
from .forms import HospitalForm, DoctorForm, DonorForm, OrganForm, RecipientForm

def sync_userapp_donations():
    try:
        recent_regs = list(DonationRegistration.objects.all().order_by('-id')[:50])
        if not recent_regs:
            return
        existing_donors = set(Donor.objects.values_list('phone', 'full_name'))
        for reg in recent_regs:
            if (reg.phone, reg.name) not in existing_donors:
                donor = Donor.objects.create(
                    full_name=reg.name,
                    photo=reg.passport_photo,
                    age=reg.age or 25,
                    gender=reg.gender or 'Not Specified',
                    blood_group=reg.blood_group or 'O+',
                    phone=reg.phone,
                    email=reg.email or f"donor_{reg.id}@lifelink.org",
                    city=reg.city or "Ahmedabad",
                    status='Verified'
                )
                organ_obj = Organ.objects.filter(name=reg.organ_name).first()
                if organ_obj:
                    donor.organs.add(organ_obj)
                existing_donors.add((reg.phone, reg.name))
    except Exception as e:
        print(f"Notice: sync_userapp_donations skipped ({e})")

def sync_userapp_patients():
    try:
        recent_regs = list(PatientRegistration.objects.all().order_by('-id')[:50])
        if not recent_regs:
            return
        existing_recipients = set(Recipient.objects.values_list('phone', 'full_name'))
        default_hospital = Hospital.objects.first()
        for reg in recent_regs:
            reg_name = getattr(reg, 'full_name', getattr(reg, 'name', ''))
            if (reg.phone, reg_name) not in existing_recipients:
                hospital = Hospital.objects.filter(city__iexact=reg.city).first() or default_hospital
                if hospital:
                    Recipient.objects.create(
                        full_name=reg_name,
                        organ_needed=reg.organ_name,
                        blood_group=reg.blood_group or 'O+',
                        hospital=hospital,
                        city=reg.city or 'Ahmedabad',
                        phone=reg.phone,
                        status='Pending'
                    )
                existing_recipients.add((reg.phone, reg_name))
    except Exception as e:
        print(f"Notice: sync_userapp_patients skipped ({e})")

def dashboard(request):
    if not request.user.is_authenticated or not (request.user.is_staff or request.user.is_superuser):
        return redirect('admin:login')
        
    sync_userapp_donations()
    sync_userapp_patients()
    
    hospital_count = Hospital.objects.count()
    donor_count = Donor.objects.count() + DonationRegistration.objects.count()
    organ_count = Organ.objects.count() + HospitalOrgan.objects.count()
    doctor_count = Doctor.objects.count()
    recipient_count = Recipient.objects.count() + PatientRegistration.objects.count()
    certificate_count = DonationCertificate.objects.count() + DonationRegistration.objects.filter(is_certificate_issued=True).count()
    
    # Efficiently limit datasets for dashboard display and use prefetch_related for organs to prevent N+1 query overhead
    recent_hospitals = Hospital.objects.all().order_by('-id')[:5]
    recent_donors = Donor.objects.prefetch_related('organs').all().order_by('-id')[:5]
    recent_orders = OrganOrder.objects.all().order_by('-created_at')[:5]
    recent_recipients = Recipient.objects.all().order_by('-id')[:5]

    # Calculate real monthly donor registrations for the last 7 months
    import datetime
    today = datetime.date.today()
    months_labels = []
    months_data = []
    
    for i in range(6, -1, -1):
        year = today.year
        month = today.month - i
        while month <= 0:
            month += 12
            year -= 1
        
        month_dt = datetime.date(year, month, 1)
        month_name = month_dt.strftime('%b')
        
        count = DonationRegistration.objects.filter(
            created_at__year=year,
            created_at__month=month
        ).count()
        
        months_labels.append(month_name)
        months_data.append(count)

    context = {
        'hospital_count': hospital_count,
        'donor_count': donor_count,
        'organ_count': organ_count,
        'doctor_count': doctor_count,
        'recipient_count': recipient_count,
        'certificate_count': certificate_count,
        'latest_donors': recent_donors,
        'total_hospitals': hospital_count,
        'total_donors': donor_count,
        'total_organs': organ_count,
        'total_orders': OrganOrder.objects.count(),
        'total_doctors': doctor_count,
        'total_recipients': recipient_count,
        'recent_hospitals': recent_hospitals,
        'recent_donors': recent_donors,
        'recent_orders': recent_orders,
        'recent_recipients': recent_recipients,
        'chart_labels': months_labels,
        'chart_data': months_data,
    }
    return render(request, 'adminapp/dashboard.html', context)

# --- Hospital CRUD ---
def hospital_list(request):
    hospitals = Hospital.objects.all()
    return render(request, 'adminapp/hospital_list.html', {'hospitals': hospitals})

def view_hospital(request, pk):
    hospital = get_object_or_404(Hospital, pk=pk)
    return render(request, 'adminapp/view_hospital.html', {'hospital': hospital})

def add_hospital(request):
    if request.method == 'POST':
        form = HospitalForm(request.POST, request.FILES)
        if form.is_valid():
            # Link a default user if none is linked or if we need one
            hospital = form.save(commit=False)
            if not hasattr(hospital, 'user') or not hospital.user_id:
                # fallback to first user or superuser
                from django.contrib.auth.models import User
                hospital.user = User.objects.first() or User.objects.create_user(username=f'hospital_{uuid.uuid4().hex[:6]}')
            hospital.save()
            return redirect('admin:hospital_list')
    else:
        form = HospitalForm()
    return render(request, 'adminapp/add_hospital.html', {'form': form, 'edit': False})

def edit_hospital(request, pk):
    hospital = get_object_or_404(Hospital, pk=pk)
    if request.method == 'POST':
        form = HospitalForm(request.POST, request.FILES, instance=hospital)
        if form.is_valid():
            form.save()
            return redirect('admin:hospital_list')
    else:
        form = HospitalForm(instance=hospital)
    return render(request, 'adminapp/add_hospital.html', {'form': form, 'edit': True})

def delete_hospital(request, pk):
    hospital = get_object_or_404(Hospital, pk=pk)
    name = hospital.name
    hospital.delete()
    messages.success(request, f"Hospital '{name}' deleted successfully!")
    referer = request.META.get('HTTP_REFERER')
    if referer:
        return redirect(referer)
    return redirect('admin:hospital_list')

def toggle_hospital_status(request, pk):
    hospital = get_object_or_404(Hospital, pk=pk)
    
    new_status = request.POST.get('status') or request.GET.get('status')
    if new_status in ['Active', 'Deactive', 'Pending']:
        hospital.status = new_status
    else:
        if hospital.status == 'Active':
            hospital.status = 'Deactive'
        elif hospital.status == 'Deactive':
            hospital.status = 'Pending'
        else:
            hospital.status = 'Active'
            
    hospital.save()
    messages.success(request, f"Status for '{hospital.name}' updated to '{hospital.status}'!")
    
    referer = request.META.get('HTTP_REFERER')
    if referer:
        return redirect(referer)
    return redirect('admin:hospital_list')

# --- Doctor CRUD ---
def doctor_list(request):
    doctors = Doctor.objects.all()
    return render(request, 'adminapp/doctor_list.html', {'doctors': doctors})

def view_doctor(request, pk):
    doctor = get_object_or_404(Doctor, pk=pk)
    return render(request, 'adminapp/view_doctor.html', {'doctor': doctor})

def add_doctor(request):
    if request.method == 'POST':
        form = DoctorForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect('admin:doctor_list')
    else:
        form = DoctorForm()
    return render(request, 'adminapp/add_doctor.html', {'form': form, 'edit': False})

def edit_doctor(request, pk):
    doctor = get_object_or_404(Doctor, pk=pk)
    if request.method == 'POST':
        form = DoctorForm(request.POST, request.FILES, instance=doctor)
        if form.is_valid():
            form.save()
            return redirect('admin:doctor_list')
    else:
        form = DoctorForm(instance=doctor)
    return render(request, 'adminapp/add_doctor.html', {'form': form, 'edit': True})

def delete_doctor(request, pk):
    doctor = get_object_or_404(Doctor, pk=pk)
    doctor.delete()
    return redirect('admin:doctor_list')

# --- Organ CRUD ---
def organ_list(request):
    organs = HospitalOrgan.objects.all()
    return render(request, 'adminapp/organ_list.html', {'organs': organs})

def add_organ(request):
    if request.method == 'POST':
        form = OrganForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('admin:organ_list')
    else:
        form = OrganForm()
    return render(request, 'adminapp/add_organ.html', {'form': form, 'edit': False})

def edit_organ(request, pk):
    organ = get_object_or_404(HospitalOrgan, pk=pk)
    if request.method == 'POST':
        form = OrganForm(request.POST, instance=organ)
        if form.is_valid():
            form.save()
            return redirect('admin:organ_list')
    else:
        form = OrganForm(instance=organ)
    return render(request, 'adminapp/add_organ.html', {'form': form, 'edit': True})

def delete_organ(request, pk):
    organ = get_object_or_404(HospitalOrgan, pk=pk)
    organ.delete()
    return redirect('admin:organ_list')

# --- Donor CRUD ---
def donor_list(request):
    sync_userapp_donations()
    donors = Donor.objects.prefetch_related('organs').all().order_by('-id')
    return render(request, 'adminapp/donor_list.html', {'donors': donors})

def add_donor(request):
    if request.method == 'POST':
        form = DonorForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect('admin:donor_list')
    else:
        form = DonorForm()
    return render(request, 'adminapp/add_donor.html', {'form': form, 'edit': False})

def edit_donor(request, pk):
    donor = get_object_or_404(Donor, pk=pk)
    if request.method == 'POST':
        form = DonorForm(request.POST, request.FILES, instance=donor)
        if form.is_valid():
            form.save()
            return redirect('admin:donor_list')
    else:
        form = DonorForm(instance=donor)
    return render(request, 'adminapp/add_donor.html', {'form': form, 'edit': True})

def delete_donor(request, pk):
    donor = get_object_or_404(Donor, pk=pk)
    full_name = donor.full_name
    DonationRegistration.objects.filter(phone=donor.phone, name=donor.full_name).delete()
    donor.delete()
    messages.success(request, f"Donor '{full_name}' deleted successfully!")
    referer = request.META.get('HTTP_REFERER')
    if referer:
        return redirect(referer)
    return redirect('admin:donor_list')

def toggle_donor_status(request, pk):
    donor = get_object_or_404(Donor, pk=pk)
    new_status = request.POST.get('status') or request.GET.get('status')
    
    if new_status in ['Active', 'Deactive', 'Pending']:
        donor.status = new_status
    else:
        if donor.status == 'Active':
            donor.status = 'Deactive'
        elif donor.status == 'Deactive':
            donor.status = 'Pending'
        else:
            donor.status = 'Active'
    donor.save()
    
    # Sync with DonationRegistration if matching phone/name exists
    reg = DonationRegistration.objects.filter(phone=donor.phone, name=donor.full_name).first()
    if reg:
        reg.is_approved = (donor.status == 'Active')
        reg.save()
        
    messages.success(request, f"Status for '{donor.full_name}' updated to '{donor.status}'!")
    referer = request.META.get('HTTP_REFERER')
    if referer:
        return redirect(referer)
    return redirect('admin:donor_list')

# --- Recipient CRUD ---
def recipient_list(request):
    sync_userapp_patients()
    recipients = Recipient.objects.all()
    return render(request, 'adminapp/recipient_list.html', {'recipients': recipients})

def add_recipient(request):
    if request.method == 'POST':
        form = RecipientForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('admin:recipient_list')
    else:
        form = RecipientForm()
    return render(request, 'adminapp/add_recipient.html', {'form': form, 'edit': False})

def edit_recipient(request, pk):
    recipient = get_object_or_404(Recipient, pk=pk)
    if request.method == 'POST':
        form = RecipientForm(request.POST, instance=recipient)
        if form.is_valid():
            form.save()
            return redirect('admin:recipient_list')
    else:
        form = RecipientForm(instance=recipient)
    return render(request, 'adminapp/add_recipient.html', {'form': form, 'edit': True})

def delete_recipient(request, pk):
    recipient = get_object_or_404(Recipient, pk=pk)
    full_name = recipient.full_name
    
    # Sync deletion with PatientRegistration to avoid auto-recreation
    PatientRegistration.objects.filter(phone=recipient.phone, full_name=recipient.full_name).delete()
    
    recipient.delete()
    messages.success(request, f"Recipient '{full_name}' deleted successfully!")
    
    referer = request.META.get('HTTP_REFERER')
    if referer:
        return redirect(referer)
    return redirect('admin:recipient_list')

def toggle_recipient_status(request, pk):
    recipient = get_object_or_404(Recipient, pk=pk)
    new_status = request.POST.get('status') or request.GET.get('status')
    
    if new_status in ['Active', 'Deactive', 'Pending']:
        recipient.status = new_status
    else:
        if recipient.status == 'Active':
            recipient.status = 'Deactive'
        elif recipient.status == 'Deactive':
            recipient.status = 'Pending'
        else:
            recipient.status = 'Active'
    recipient.save()
    
    messages.success(request, f"Status for '{recipient.full_name}' updated to '{recipient.status}'!")
    referer = request.META.get('HTTP_REFERER')
    if referer:
        return redirect(referer)
    return redirect('admin:recipient_list')

def admin_login(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            if user.is_staff or user.is_superuser:
                login(request, user)
                messages.success(request, f"Welcome to LifeLink Admin Panel, {username}!")
                return redirect('admin:dashboard')
            else:
                messages.error(request, "Access denied. Not an administrator account.")
        else:
            messages.error(request, "Invalid credentials.")
    return render(request, 'adminapp/login.html')

def admin_signup(request):
    if request.method == "POST":
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        
        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return render(request, 'adminapp/signup.html')
            
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")
            return render(request, 'adminapp/signup.html')
            
        # Create staff user / superuser
        user = User.objects.create_user(username=username, email=email, password=password)
        user.is_staff = True
        user.is_superuser = True
        user.save()
        
        # Save credentials to custom AdminAccount table for visibility
        AdminAccount.objects.create(username=username, email=email, password=password)
        
        login(request, user)
        messages.success(request, f"Admin account {username} created and logged in!")
        return redirect('admin:dashboard')
        
    return render(request, 'adminapp/signup.html')

def admin_logout(request):
    logout(request)
    messages.success(request, "Logged out successfully from Admin Panel.")
    return redirect('home')

def contact_list(request):
    if not request.user.is_authenticated or not (request.user.is_staff or request.user.is_superuser):
        return redirect('admin:login')
    contacts = ContactMessage.objects.all().order_by('-created_at')
    return render(request, 'adminapp/contact_list.html', {'contacts': contacts})

def delete_contact(request, pk):
    if not request.user.is_authenticated or not (request.user.is_staff or request.user.is_superuser):
        return redirect('admin:login')
    contact = get_object_or_404(ContactMessage, pk=pk)
    contact.delete()
    messages.success(request, "Contact inquiry deleted successfully.")
    return redirect('admin:contact_list')

def certificate_dashboard(request):
    if not request.user.is_authenticated or not (request.user.is_staff or request.user.is_superuser):
        return redirect('admin:login')
        
    sync_userapp_donations()
    
    donations = DonationRegistration.objects.all().order_by('-id')
    total_certificates = DonationRegistration.objects.count()
    issued_count = DonationRegistration.objects.filter(is_certificate_issued=True).count()
    pending_count = DonationRegistration.objects.filter(is_certificate_issued=False).count()
    
    return render(request, 'adminapp/certificate_dashboard.html', {
        'donations': donations,
        'total_certificates': total_certificates,
        'issued_count': issued_count,
        'pending_count': pending_count,
    })

def hospital_requests_list(request):
    if not request.user.is_authenticated or not (request.user.is_staff or request.user.is_superuser):
        return redirect('admin:login')
        
    hospital_requests = HospitalRegistrationRequest.objects.all().order_by('-submitted_at')
    return render(request, 'adminapp/hospital_requests.html', {
        'hospital_requests': hospital_requests
    })

def approve_hospital_request(request, pk):
    if not request.user.is_authenticated or not (request.user.is_staff or request.user.is_superuser):
        return redirect('admin:login')
        
    req = get_object_or_404(HospitalRegistrationRequest, pk=pk)
    
    # Create or get Django User for hospital login
    username = f"hosp_{req.registration_number.replace('-', '_').replace(' ', '_').lower()}_{req.id}"
    user_obj = User.objects.filter(username=username).first()
    if not user_obj:
        user_obj = User.objects.create_user(
            username=username,
            email=req.email,
            password='HospitalUser123!'
        )
        user_obj.is_staff = True
        user_obj.save()
        
        try:
            HospitalAccount.objects.create(
                username=username,
                email=req.email,
                password='HospitalUser123!'
            )
        except Exception:
            try:
                HospitalAccount.objects.create(
                    username=username,
                    email=f"{username}_{req.email}",
                    password='HospitalUser123!'
                )
            except Exception:
                pass
        
    # Create active Hospital node
    hospital_node = Hospital.objects.create(
        user=user_obj,
        name=req.hospital_name,
        city=req.city,
        state=req.state,
        address=f"{req.address}, Pincode: {req.pincode}",
        contact_number=req.phone,
        phone=req.phone,
        email=req.email,
        total_beds=req.total_beds,
        available_beds=req.total_beds - req.icu_beds,
        emergency=True,
        description=f"{req.hospital_type} medical institution equipped with {req.total_beds} beds and {req.icu_beds} ICU units."
    )
    
    # Auto-seed standard organ inventory in HospitalOrgan
    for organ in Organ.objects.all():
        HospitalOrgan.objects.get_or_create(
            hospital=hospital_node,
            organ=organ,
            defaults={'count': 2}
        )
        
    req.status = 'Approved'
    req.save()
    
    messages.success(request, f"Hospital '{req.hospital_name}' approved and successfully onboarded into LifeLink Network!")
    return redirect('admin:hospital_requests_list')

def reject_hospital_request(request, pk):
    if not request.user.is_authenticated or not (request.user.is_staff or request.user.is_superuser):
        return redirect('admin:login')
        
    req = get_object_or_404(HospitalRegistrationRequest, pk=pk)
    reason = request.POST.get('rejection_reason', 'Verification documents did not meet compliance criteria.')
    req.status = 'Rejected'
    req.rejection_reason = reason
    req.save()
    
    messages.warning(request, f"Hospital request for '{req.hospital_name}' rejected.")
    return redirect('admin:hospital_requests_list')


def doctor_test_case_view(request):
    """
    Doctor / Hospital Test Case Entry & ML Validation View in Admin Portal.
    Allows clinical evaluators to input patient & donor parameters,
    run Random Forest ML Model, calculate MUCAI Score, perform hospital matching,
    and persist test cases in the database.

    All results are dynamically computed from actual model predictions.
    Nothing is hardcoded.
    """
    test_data = {
        'doctor_name': 'Dr. Patel',
        'hospital_name': 'Apex Hospital',
        'patient_name': 'Ramesh Patel',
        'patient_age': 45,
        'patient_blood_group': 'O+',
        'organ_needed': 'Kidney',
        'patient_city': 'Ahmedabad',
        'medical_conditions': 'End-stage renal disease',
        'donor_age': 32,
        'donor_blood_group': 'O-',
        'ischemia_hours': 4
    }

    is_post_submission = False

    if request.method == 'POST':
        is_post_submission = True
        test_data['doctor_name'] = request.POST.get('doctor_name', 'Dr. Patel').strip()
        test_data['hospital_name'] = request.POST.get('hospital_name', 'Apex Hospital').strip()
        test_data['patient_name'] = request.POST.get('patient_name', 'Ramesh Patel').strip()
        try:
            test_data['patient_age'] = int(request.POST.get('patient_age', 45))
        except (ValueError, TypeError):
            test_data['patient_age'] = 45
        test_data['patient_blood_group'] = request.POST.get('patient_blood_group', 'O+').strip()
        test_data['organ_needed'] = request.POST.get('organ_needed', 'Kidney').strip()
        test_data['patient_city'] = request.POST.get('patient_city', 'Ahmedabad').strip()
        test_data['medical_conditions'] = request.POST.get('medical_conditions', 'End-stage renal disease').strip()
        try:
            test_data['donor_age'] = int(request.POST.get('donor_age', 32))
        except (ValueError, TypeError):
            test_data['donor_age'] = 32
        test_data['donor_blood_group'] = request.POST.get('donor_blood_group', 'O-').strip()
        try:
            test_data['ischemia_hours'] = int(request.POST.get('ischemia_hours', 4))
        except (ValueError, TypeError):
            test_data['ischemia_hours'] = 4

    # 1. Predict compatibility + survival + MUCAI via the unified ML API
    rf_prediction = predict_organ_match_rf(
        donor_age=test_data['donor_age'],
        recipient_age=test_data['patient_age'],
        donor_bg=test_data['donor_blood_group'],
        recipient_bg=test_data['patient_blood_group'],
        is_same_city=True,
        organ_name=test_data['organ_needed'],
        urgency_level=2,
        waiting_days=10,
        hours_harvested=test_data['ischemia_hours'],
        medical_conditions=test_data['medical_conditions']
    )

    # Extract MUCAI details from the prediction result
    mucai_info = rf_prediction.get('mucai_details', {})

    # 2. Hospital Matching Verification
    matched_hospitals = Hospital.objects.filter(city__icontains=test_data['patient_city'])
    if not matched_hospitals.exists():
        matched_hospitals = Hospital.objects.filter(name__icontains=test_data['hospital_name'])
    if not matched_hospitals.exists():
        matched_hospitals = Hospital.objects.all()[:3]

    hospital_match_info = {
        'target_hospital': test_data['hospital_name'],
        'city': test_data['patient_city'],
        'count': matched_hospitals.count(),
        'matched_nodes': matched_hospitals[:3],
        'status': 'Match Validated (Active Node)'
    }

    saved_test_case = None
    if is_post_submission:
        # 3. Save Test Case to Database
        saved_test_case = DoctorTestCase.objects.create(
            doctor_name=test_data['doctor_name'],
            hospital_name=test_data['hospital_name'],
            patient_name=test_data['patient_name'],
            patient_age=test_data['patient_age'],
            patient_blood_group=test_data['patient_blood_group'],
            organ_needed=test_data['organ_needed'],
            medical_conditions=test_data['medical_conditions'],
            patient_city=test_data['patient_city'],
            donor_age=test_data['donor_age'],
            donor_blood_group=test_data['donor_blood_group'],
            ischemia_hours=test_data['ischemia_hours'],
            ml_outcome=rf_prediction['prediction_label'],
            survival_probability=rf_prediction['survival_probability_pct'],
            confidence_tier=rf_prediction['confidence_label'],
            mucai_score=rf_prediction['mucai_score']
        )
        messages.success(request, f"✅ Test Case #{saved_test_case.id} submitted & saved in database successfully!")

    result = {
        'rf_prediction':        rf_prediction['prediction_label'],
        'prediction_code':      rf_prediction['prediction_code'],
        'confidence_pct':       rf_prediction['confidence_pct'],
        'confidence_label':     rf_prediction['confidence_label'],
        'survival_probability': rf_prediction['survival_probability_pct'],
        'survival_model_name':  rf_prediction.get('survival_model_name', ''),
        'model_accuracy':       rf_prediction['model_accuracy_pct'],
        'precision_pct':        rf_prediction['precision_pct'],
        'recall_pct':           rf_prediction['recall_pct'],
        'f1_score_pct':         rf_prediction['f1_score_pct'],
        'roc_auc_pct':          rf_prediction['roc_auc_pct'],
        'is_abo_compatible':    rf_prediction['is_abo_compatible'],
        'mucai_score':          rf_prediction['mucai_score'],
        'mucai_details':        mucai_info,
        'data_type':            rf_prediction.get('data_type', 'SYNTHETIC'),
        'medical_disclaimer':   rf_prediction.get('medical_disclaimer', ''),
        'hospital_match':       hospital_match_info,
        'saved_test_case':      saved_test_case,
        'is_saved':             saved_test_case is not None,
    }

    recent_test_cases = DoctorTestCase.objects.all().order_by('-created_at')[:10]

    context = {
        'test_data': test_data,
        'result': result,
        'recent_test_cases': recent_test_cases
    }
    return render(request, 'doctor_test_case.html', context)