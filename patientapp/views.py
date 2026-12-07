from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.models import User
from userapp.models import Organ, Hospital, Doctor, UserAccount
from .models import PatientProfile, OrganRequest, PatientAppointment, PatientNotification, PatientAccount, PatientLoginLog
from datetime import date, timedelta, time

def get_patient_user(request):
    if request.user.is_authenticated:
        return request.user
    # Get or create a fallback default patient user
    user, created = User.objects.get_or_create(
        username='default_patient',
        defaults={
            'email': 'patient@example.com',
            'first_name': 'Default',
            'last_name': 'Patient'
        }
    )
    if created:
        user.set_password('password123')
        user.save()
    return user

def get_patient_profile(user):
    profile, created = PatientProfile.objects.get_or_create(
        user=user,
        defaults={
            'full_name': user.get_full_name() or user.username,
            'blood_group': 'B+',
            'age': 35,
            'gender': 'Male',
            'phone': '+91 98765 12345',
            'city': 'Ahmedabad',
            'weight': 68,
            'medical_history': 'Diagnosed with chronic kidney ailment, undergoing dialysis.'
        }
    )
    
    # Auto-seed mock data if this patient profile has no organ requests
    if OrganRequest.objects.filter(patient=profile).count() == 0:
        # Seed Organs
        kidney, _ = Organ.objects.get_or_create(name="Kidney")
        heart, _ = Organ.objects.get_or_create(name="Heart")
        
        # Seed Hospital & Doctor
        hospital = Hospital.objects.first()
        if not hospital:
            hospital = Hospital.objects.create(
                name="Lifeline General Hospital",
                email="contact@lifeline.org",
                phone="+91 98765 43200",
                city="Ahmedabad",
                address="100, Medical Zone Road, near Transit Center"
            )
        doctor = Doctor.objects.first()
        if not doctor:
            doctor = Doctor.objects.create(
                name="Dr. Rajesh Mehta",
                specialty="Transplant Surgery",
                department="Surgery",
                hospital=hospital,
                phone="+91 98765 11111",
                email="rajesh.mehta@lifeline.org"
            )
            
        # Seed Mock Organ Requests
        OrganRequest.objects.create(
            patient=profile,
            organ=kidney,
            hospital=hospital,
            medical_conditions='Chronic kidney failure, stage 5. Active dialysis treatment.',
            status='Approved'
        )
        OrganRequest.objects.create(
            patient=profile,
            organ=heart,
            hospital=hospital,
            medical_conditions='Mild cardiomyopathy, seeking clinical observation.',
            status='Pending'
        )
        
        # Seed Mock Appointment
        PatientAppointment.objects.create(
            patient=profile,
            hospital=hospital,
            doctor=doctor,
            date=date.today() + timedelta(days=3),
            time=time(11, 30),
            reason='Pre-transplant clinical assessment and matching review.',
            status='Scheduled'
        )
        
        # Seed Mock Notifications
        PatientNotification.objects.create(
            patient=profile,
            message='Welcome to LifeLink Patient Portal! Your account has been successfully initialized.',
            is_read=True
        )
        PatientNotification.objects.create(
            patient=profile,
            message='Your request for Kidney transplant has been Approved after initial hospital evaluation.',
            is_read=False
        )
        PatientNotification.objects.create(
            patient=profile,
            message='New screening appointment scheduled with Lifeline General Hospital for matching.',
            is_read=False
        )
        
    return profile

def patient_logout(request):
    logout(request)
    messages.success(request, "Logged out from Patient Portal.")
    return redirect('home')

def dashboard(request):
    if not request.user.is_authenticated:
        return redirect('patient:login')
    user = get_patient_user(request)
    profile = get_patient_profile(user)
    
    requests_qs = OrganRequest.objects.filter(patient=profile).order_by('-registered_at')
    appointments = PatientAppointment.objects.filter(patient=profile).order_by('date', 'time')
    notifications = PatientNotification.objects.filter(patient=profile).order_by('-created_at')[:5]
    
    # Counts
    total_requests = requests_qs.count()
    approved_requests = requests_qs.filter(status='Approved').count()
    upcoming_appointments = appointments.filter(status='Scheduled').count()
    unread_notifications = PatientNotification.objects.filter(patient=profile, is_read=False).count()
    
    context = {
        'profile': profile,
        'requests': requests_qs[:3],
        'appointments': appointments[:3],
        'notifications': notifications,
        'total_requests': total_requests,
        'approved_requests': approved_requests,
        'upcoming_appointments': upcoming_appointments,
        'unread_notifications': unread_notifications,
        'active_tab': 'dashboard'
    }
    return render(request, 'patientapp/dashboard.html', context)

def profile_view(request):
    user = get_patient_user(request)
    profile = get_patient_profile(user)
    
    if request.method == "POST":
        profile.full_name = request.POST.get('full_name')
        profile.phone = request.POST.get('phone')
        profile.blood_group = request.POST.get('blood_group')
        age = request.POST.get('age')
        profile.age = int(age) if age else None
        weight = request.POST.get('weight')
        profile.weight = int(weight) if weight else None
        profile.gender = request.POST.get('gender')
        profile.city = request.POST.get('city')
        profile.medical_history = request.POST.get('medical_history')
        
        # Save photo if uploaded
        if 'photo' in request.FILES:
            profile.photo = request.FILES['photo']
            
        profile.save()
        messages.success(request, "Your profile has been updated successfully.")
        return redirect('patient:profile')
        
    context = {
        'profile': profile,
        'active_tab': 'profile'
    }
    return render(request, 'patientapp/profile.html', context)

def request_organ(request):
    user = get_patient_user(request)
    profile = get_patient_profile(user)
    
    # Ensure there are organs seeded
    organs = Organ.objects.all()
    if organs.count() == 0:
        organs_list = ["Heart", "Kidney", "Liver", "Lung", "Cornea", "Pancreas"]
        for o_name in organs_list:
            Organ.objects.get_or_create(name=o_name)
        organs = Organ.objects.all()
        
    hospitals = Hospital.objects.filter(status='Active')
    if hospitals.count() == 0:
        # Fallback if database is empty
        Hospital.objects.create(
            name="Lifeline General Hospital",
            email="contact@lifeline.org",
            phone="+91 98765 43200",
            city="Ahmedabad",
            address="100, Medical Zone Road, near Transit Center"
        )
        hospitals = Hospital.objects.filter(status='Active')
        
    if request.method == "POST":
        organ_id = request.POST.get('organ_id')
        hospital_id = request.POST.get('hospital_id')
        conditions = request.POST.get('medical_conditions')
        
        selected_organ = get_object_or_404(Organ, id=organ_id)
        selected_hospital = get_object_or_404(Hospital, id=hospital_id, status='Active') if hospital_id else None
        
        # Prevent duplicate active requests for the same organ
        existing = OrganRequest.objects.filter(patient=profile, organ=selected_organ, status__in=['Pending', 'Approved']).exists()
        if existing:
            messages.warning(request, f"You already have an active request for a {selected_organ.name} transplant.")
            return redirect('patient:request_status')
            
        # Create request entry
        req = OrganRequest.objects.create(
            patient=profile,
            organ=selected_organ,
            hospital=selected_hospital,
            medical_conditions=conditions,
            status='Pending'
        )
        
        # Create Notification
        PatientNotification.objects.create(
            patient=profile,
            message=f"You successfully registered a request for {selected_organ.name} transplant at {selected_hospital.name if selected_hospital else 'a matching hospital'}. Screening processes will begin."
        )
        
        messages.success(request, f"Organ transplant request for {selected_organ.name} successfully submitted!")
        return redirect('patient:request_status')
        
    context = {
        'profile': profile,
        'organs': organs,
        'hospitals': hospitals,
        'active_tab': 'request_organ'
    }
    return render(request, 'patientapp/request_organ.html', context)

def request_status(request):
    user = get_patient_user(request)
    profile = get_patient_profile(user)
    requests_qs = OrganRequest.objects.filter(patient=profile).order_by('-registered_at')
    
    context = {
        'profile': profile,
        'requests': requests_qs,
        'active_tab': 'request_status'
    }
    return render(request, 'patientapp/request_status.html', context)

def appointments_view(request):
    user = get_patient_user(request)
    profile = get_patient_profile(user)
    
    hospitals = Hospital.objects.filter(status='Active')
    doctors = Doctor.objects.all()
    
    if request.method == "POST":
        hospital_id = request.POST.get('hospital_id')
        doctor_id = request.POST.get('doctor_id')
        date_str = request.POST.get('date')
        time_str = request.POST.get('time')
        reason = request.POST.get('reason', 'General Health Assessment for Transplant matching')
        
        hospital = get_object_or_404(Hospital, id=hospital_id, status='Active')
        doctor = get_object_or_404(Doctor, id=doctor_id) if doctor_id else None
        
        # Create Appointment
        appointment = PatientAppointment.objects.create(
            patient=profile,
            hospital=hospital,
            doctor=doctor,
            date=date_str,
            time=time_str,
            reason=reason,
            status='Scheduled'
        )
        
        # Notify
        PatientNotification.objects.create(
            patient=profile,
            message=f"New appointment scheduled on {date_str} at {time_str} with {hospital.name}."
        )
        
        messages.success(request, f"Appointment successfully scheduled with {hospital.name}!")
        return redirect('patient:appointments')
        
    appointments = PatientAppointment.objects.filter(patient=profile).order_by('date', 'time')
    
    context = {
        'profile': profile,
        'appointments': appointments,
        'hospitals': hospitals,
        'doctors': doctors,
        'active_tab': 'appointments'
    }
    return render(request, 'patientapp/appointments.html', context)

def notifications_view(request):
    user = get_patient_user(request)
    profile = get_patient_profile(user)
    
    if request.method == "POST":
        action = request.POST.get('action')
        if action == "mark_all_read":
            PatientNotification.objects.filter(patient=profile).update(is_read=True)
            messages.success(request, "All notifications marked as read.")
        elif action == "clear_all":
            PatientNotification.objects.filter(patient=profile).delete()
            messages.success(request, "Notifications cleared.")
        return redirect('patient:notifications')
        
    notifications = PatientNotification.objects.filter(patient=profile).order_by('-created_at')
    
    context = {
        'profile': profile,
        'notifications': notifications,
        'active_tab': 'notifications'
    }
    return render(request, 'patientapp/notifications.html', context)

def settings_view(request):
    user = get_patient_user(request)
    profile = get_patient_profile(user)
    
    if request.method == "POST":
        action = request.POST.get('action')
        
        if action == "update_account":
            email = request.POST.get('email')
            username = request.POST.get('username')
            
            if username and username != user.username:
                if User.objects.filter(username=username).exclude(id=user.id).exists():
                    messages.error(request, "Username is already taken.")
                    return redirect('patient:settings')
                user.username = username
                
            if email:
                user.email = email
                
            user.save()
            messages.success(request, "Account settings updated.")
            
        elif action == "change_password":
            old_pass = request.POST.get('old_password')
            new_pass = request.POST.get('new_password')
            confirm_pass = request.POST.get('confirm_password')
            
            if not user.check_password(old_pass):
                messages.error(request, "Incorrect current password.")
                return redirect('patient:settings')
                
            if new_pass != confirm_pass:
                messages.error(request, "New passwords do not match.")
                return redirect('patient:settings')
                
            user.set_password(new_pass)
            user.save()
            update_session_auth_hash(request, user) # Prevents logging out
            messages.success(request, "Password successfully updated.")
            
        return redirect('patient:settings')
        
    context = {
        'profile': profile,
        'active_tab': 'settings'
    }
    return render(request, 'patientapp/settings.html', context)

def patient_login(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # Check custom backend / PatientAccount table first
        # Because we want to support logins from the database (saved in PatientAccount table)
        patient_acc = PatientAccount.objects.filter(username=username, password=password).first()
        
        user = None
        if patient_acc:
            # We found a match in PatientAccount. Now ensure a Django User exists
            user = User.objects.filter(username=username).first()
            if not user:
                user = User.objects.create_user(username=username, email=patient_acc.email, password=password)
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
            
            # Make sure a UserAccount exists as well
            UserAccount.objects.get_or_create(
                username=username,
                defaults={'email': patient_acc.email, 'password': password}
            )
            
            # Authenticate the user
            user = authenticate(request, username=username, password=password)
            
        if not user:
            # Fallback to standard Django authentication just in case
            user = authenticate(request, username=username, password=password)
            
        if user is not None:
            login(request, user)
            get_patient_profile(user)
            # Log successful login to database
            PatientLoginLog.objects.create(username=username, status='Success')
            messages.success(request, f"Welcome back, {username}!")
            return redirect('patient:dashboard')
        else:
            # Log failed login to database
            PatientLoginLog.objects.create(username=username, status='Failed')
            messages.error(request, "Invalid username or password.")
    return render(request, 'patientapp/login.html')

def patient_signup(request):
    if request.method == "POST":
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        
        full_name = request.POST.get('full_name')
        phone = request.POST.get('phone')
        age = request.POST.get('age')
        weight = request.POST.get('weight')
        gender = request.POST.get('gender')
        blood_group = request.POST.get('blood_group')
        city = request.POST.get('city')
        
        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return render(request, 'patientapp/signup.html')
            
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")
            return render(request, 'patientapp/signup.html')
            
        user = User.objects.create_user(username=username, email=email, password=password)
        
        # Create PatientProfile
        PatientProfile.objects.create(
            user=user,
            full_name=full_name,
            phone=phone,
            age=int(age) if age else None,
            weight=int(weight) if weight else None,
            gender=gender,
            blood_group=blood_group,
            city=city
        )
        
        # Save credentials to custom PatientAccount table for visibility
        PatientAccount.objects.create(username=username, email=email, password=password)
        
        login(request, user)
        messages.success(request, "Patient account created successfully!")
        return redirect('patient:dashboard')
        
    return render(request, 'patientapp/signup.html')
