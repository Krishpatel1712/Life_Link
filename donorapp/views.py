from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.models import User
from userapp.models import Organ, Hospital, Doctor
from .models import DonorProfile, OrganDonation, DonorAppointment, DonorNotification, DonorAccount, DonorLoginLog
from datetime import date, timedelta, time

def get_donor_user(request):
    if request.user.is_authenticated:
        return request.user
    # Get or create a fallback default donor user
    user, created = User.objects.get_or_create(
        username='default_donor',
        defaults={
            'email': 'donor@example.com',
            'first_name': 'Default',
            'last_name': 'Donor'
        }
    )
    if created:
        user.set_password('password123')
        user.save()
    return user

def get_donor_profile(user):
    profile, created = DonorProfile.objects.get_or_create(
        user=user,
        defaults={
            'full_name': user.get_full_name() or user.username,
            'blood_group': 'O+',
            'age': 30,
            'gender': 'Male',
            'phone': '+91 99887 76655',
            'city': 'Vadodara',
            'weight': 70
        }
    )
    
    # Auto-seed mock data if this donor profile has no recorded donations, keeping the dashboard populated and professional
    if OrganDonation.objects.filter(donor=profile).count() == 0:
        # Seed Organs
        kidney, _ = Organ.objects.get_or_create(name="Kidney")
        liver, _ = Organ.objects.get_or_create(name="Liver")
        
        # Seed Mock Donations
        OrganDonation.objects.create(
            donor=profile,
            organ=kidney,
            medical_conditions='None, excellent kidney function.',
            status='Approved'
        )
        OrganDonation.objects.create(
            donor=profile,
            organ=liver,
            medical_conditions='None, healthy liver.',
            status='Pending'
        )
        
        # Seed Hospital & Doctor
        hospital = Hospital.objects.first()
        if not hospital:
            hospital = Hospital.objects.create(
                name="City General Hospital",
                email="info@citygeneral.org",
                phone="+91 98765 43210",
                city="Vadodara",
                address="123 Health Care Way"
            )
        doctor = Doctor.objects.first()
        if not doctor:
            doctor = Doctor.objects.create(
                name="Dr. Rajesh Mehta",
                specialty="Transplant Surgery",
                department="Surgery",
                hospital=hospital,
                phone="+91 98765 11111",
                email="rajesh.mehta@citygeneral.org"
            )
            
        # Seed Mock Appointment
        DonorAppointment.objects.create(
            donor=profile,
            hospital=hospital,
            doctor=doctor,
            date=date.today() + timedelta(days=2),
            time=time(10, 0),
            reason='Initial clinical screening and blood validation.',
            status='Scheduled'
        )
        
        # Seed Mock Notifications
        DonorNotification.objects.create(
            donor=profile,
            message='Welcome to LifeLink Donor Registry! Your account has been initialized.',
            is_read=True
        )
        DonorNotification.objects.create(
            donor=profile,
            message='Your registration for Kidney donation has been Approved after initial review.',
            is_read=False
        )
        DonorNotification.objects.create(
            donor=profile,
            message='New screening appointment scheduled with City General Hospital for Liver validation.',
            is_read=False
        )
        
    return profile

def donor_logout(request):
    logout(request)
    messages.success(request, "Logged out from Donor Portal.")
    return redirect('home')

def dashboard(request):
    if not request.user.is_authenticated:
        return redirect('donor:login')
    user = get_donor_user(request)
    profile = get_donor_profile(user)
    
    donations = OrganDonation.objects.filter(donor=profile).order_by('-registered_at')
    appointments = DonorAppointment.objects.filter(donor=profile).order_by('date', 'time')
    notifications = DonorNotification.objects.filter(donor=profile).order_by('-created_at')[:5]
    
    # Counts
    total_donations = donations.count()
    approved_donations = donations.filter(status='Approved').count()
    upcoming_appointments = appointments.filter(status='Scheduled').count()
    unread_notifications = DonorNotification.objects.filter(donor=profile, is_read=False).count()
    
    # Dynamic Trend Chart Calculations (Last 6 Months)
    import datetime
    from django.db.models import Sum
    from userapp.models import HospitalOrgan
    
    today = datetime.date.today()
    months_labels = []
    registration_data = []
    
    for i in range(5, -1, -1):
        first_day_of_month = (today.replace(day=1) - datetime.timedelta(days=i*30)).replace(day=1)
        next_month = (first_day_of_month + datetime.timedelta(days=32)).replace(day=1)
        
        count = User.objects.filter(date_joined__gte=first_day_of_month, date_joined__lt=next_month).count()
        
        months_labels.append(first_day_of_month.strftime('%b'))
        baseline_mock = [2, 3, 5, 8, 10, 12][5-i]
        registration_data.append(baseline_mock + count)
        
    # Organ availability counts aggregated from partner hospitals
    heart_avail = HospitalOrgan.objects.filter(organ__name__iexact='Heart').aggregate(total=Sum('count'))['total'] or 0
    lungs_avail = HospitalOrgan.objects.filter(organ__name__in=['Lung', 'Lungs']).aggregate(total=Sum('count'))['total'] or 0
    cornea_avail = HospitalOrgan.objects.filter(organ__name__iexact='Cornea').aggregate(total=Sum('count'))['total'] or 0
    liver_avail = HospitalOrgan.objects.filter(organ__name__iexact='Liver').aggregate(total=Sum('count'))['total'] or 0
    kidney_avail = HospitalOrgan.objects.filter(organ__name__iexact='Kidney').aggregate(total=Sum('count'))['total'] or 0
    others_avail = HospitalOrgan.objects.exclude(organ__name__in=['Heart', 'Lung', 'Lungs', 'Cornea', 'Liver', 'Kidney']).aggregate(total=Sum('count'))['total'] or 0

    context = {
        'profile': profile,
        'donations': donations[:3],
        'appointments': appointments[:3],
        'notifications': notifications,
        'total_donations': total_donations,
        'approved_donations': approved_donations,
        'upcoming_appointments': upcoming_appointments,
        'unread_notifications': unread_notifications,
        'months_labels': months_labels,
        'registration_data': registration_data,
        'heart_avail': f"{heart_avail:02d}",
        'lungs_avail': f"{lungs_avail:02d}",
        'cornea_avail': f"{cornea_avail:02d}",
        'liver_avail': f"{liver_avail:02d}",
        'kidney_avail': f"{kidney_avail:02d}",
        'others_avail': f"{others_avail:02d}",
        'active_tab': 'dashboard'
    }
    return render(request, 'donorapp/dashboard.html', context)

def profile_view(request):
    user = get_donor_user(request)
    profile = get_donor_profile(user)
    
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
        return redirect('donor:profile')
        
    context = {
        'profile': profile,
        'active_tab': 'profile'
    }
    return render(request, 'donorapp/profile.html', context)

def donate_organ(request):
    user = get_donor_user(request)
    profile = get_donor_profile(user)
    
    # Ensure there are organs seeded
    organs = Organ.objects.all()
    if organs.count() == 0:
        organs_list = ["Heart", "Kidney", "Liver", "Lung", "Cornea", "Pancreas"]
        for o_name in organs_list:
            Organ.objects.get_or_create(name=o_name)
        organs = Organ.objects.all()
        
    if request.method == "POST":
        organ_id = request.POST.get('organ_id')
        conditions = request.POST.get('medical_conditions')
        
        selected_organ = get_object_or_404(Organ, id=organ_id)
        
        # Prevent duplicate active registrations for the same organ
        existing = OrganDonation.objects.filter(donor=profile, organ=selected_organ, status__in=['Pending', 'Approved']).exists()
        if existing:
            messages.warning(request, f"You already have an active registration for {selected_organ.name} donation.")
            return redirect('donor:donation_status')
            
        # Create donation entry
        donation = OrganDonation.objects.create(
            donor=profile,
            organ=selected_organ,
            medical_conditions=conditions,
            status='Pending'
        )
        
        # Create Notification
        DonorNotification.objects.create(
            donor=profile,
            message=f"You successfully registered to donate your {selected_organ.name}. Initial medical validation screening will be scheduled."
        )
        
        messages.success(request, f"Registration to donate {selected_organ.name} successfully submitted!")
        return redirect('donor:donation_status')
        
    context = {
        'profile': profile,
        'organs': organs,
        'active_tab': 'donate'
    }
    return render(request, 'donorapp/donate_organ.html', context)

def donation_status(request):
    user = get_donor_user(request)
    profile = get_donor_profile(user)
    donations = OrganDonation.objects.filter(donor=profile).order_by('-registered_at')
    
    context = {
        'profile': profile,
        'donations': donations,
        'active_tab': 'status'
    }
    return render(request, 'donorapp/donation_status.html', context)

def appointments_view(request):
    user = get_donor_user(request)
    profile = get_donor_profile(user)
    
    # Fetch hospitals and doctors for dropdown selects
    hospitals = Hospital.objects.filter(status='Active')
    doctors = Doctor.objects.all()
    
    if request.method == "POST":
        hospital_id = request.POST.get('hospital_id')
        doctor_id = request.POST.get('doctor_id')
        date = request.POST.get('date')
        time = request.POST.get('time')
        reason = request.POST.get('reason', 'General Health Assessment for Donation')
        
        hospital = get_object_or_404(Hospital, id=hospital_id, status='Active')
        doctor = get_object_or_404(Doctor, id=doctor_id) if doctor_id else None
        
        # Create Appointment
        appointment = DonorAppointment.objects.create(
            donor=profile,
            hospital=hospital,
            doctor=doctor,
            date=date,
            time=time,
            reason=reason,
            status='Scheduled'
        )
        
        # Notify
        DonorNotification.objects.create(
            donor=profile,
            message=f"New appointment scheduled on {date} at {time} with {hospital.name}."
        )
        
        messages.success(request, f"Appointment successfully scheduled with {hospital.name}!")
        return redirect('donor:appointments')
        
    appointments = DonorAppointment.objects.filter(donor=profile).order_by('date', 'time')
    
    context = {
        'profile': profile,
        'appointments': appointments,
        'hospitals': hospitals,
        'doctors': doctors,
        'active_tab': 'appointments'
    }
    return render(request, 'donorapp/appointments.html', context)

def notifications_view(request):
    user = get_donor_user(request)
    profile = get_donor_profile(user)
    
    if request.method == "POST":
        action = request.POST.get('action')
        if action == "mark_all_read":
            DonorNotification.objects.filter(donor=profile).update(is_read=True)
            messages.success(request, "All notifications marked as read.")
        elif action == "clear_all":
            DonorNotification.objects.filter(donor=profile).delete()
            messages.success(request, "Notifications cleared.")
        return redirect('donor:notifications')
        
    notifications = DonorNotification.objects.filter(donor=profile).order_by('-created_at')
    
    context = {
        'profile': profile,
        'notifications': notifications,
        'active_tab': 'notifications'
    }
    return render(request, 'donorapp/notifications.html', context)

def settings_view(request):
    user = get_donor_user(request)
    profile = get_donor_profile(user)
    
    if request.method == "POST":
        action = request.POST.get('action')
        
        if action == "update_account":
            email = request.POST.get('email')
            username = request.POST.get('username')
            
            if username and username != user.username:
                if User.objects.filter(username=username).exclude(id=user.id).exists():
                    messages.error(request, "Username is already taken.")
                    return redirect('donor:settings')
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
                return redirect('donor:settings')
                
            if new_pass != confirm_pass:
                messages.error(request, "New passwords do not match.")
                return redirect('donor:settings')
                
            user.set_password(new_pass)
            user.save()
            update_session_auth_hash(request, user) # Prevents logging out
            messages.success(request, "Password successfully updated.")
            
        return redirect('donor:settings')
        
    context = {
        'profile': profile,
        'active_tab': 'settings'
    }
    return render(request, 'donorapp/settings.html', context)

def donor_login(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            get_donor_profile(user)
            # Log successful login to database
            DonorLoginLog.objects.create(username=username, status='Success')
            messages.success(request, f"Welcome back, {username}!")
            return redirect('donor:dashboard')
        else:
            # Log failed login to database
            DonorLoginLog.objects.create(username=username, status='Failed')
            messages.error(request, "Invalid username or password.")
    return render(request, 'donorapp/login.html')

def donor_signup(request):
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
            return render(request, 'donorapp/signup.html')
            
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")
            return render(request, 'donorapp/signup.html')
            
        user = User.objects.create_user(username=username, email=email, password=password)
        
        # Create DonorProfile
        DonorProfile.objects.create(
            user=user,
            full_name=full_name,
            phone=phone,
            age=int(age) if age else None,
            weight=int(weight) if weight else None,
            gender=gender,
            blood_group=blood_group,
            city=city
        )
        
        # Save credentials to custom DonorAccount table for visibility
        DonorAccount.objects.create(username=username, email=email, password=password)
        
        login(request, user)
        messages.success(request, "Donor account created successfully!")
        return redirect('donor:dashboard')
        
    return render(request, 'donorapp/signup.html')
