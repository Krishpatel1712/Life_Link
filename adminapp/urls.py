from django.urls import path
from . import views

app_name = 'admin'

urlpatterns = [
    path('login/', views.admin_login, name='login'),
    path('signup/', views.admin_signup, name='signup'),
    path('logout/', views.admin_logout, name='logout'),
    path('', views.dashboard, name='dashboard'),
    
    # Hospital CRUD & Verification Requests
    path('hospitals/', views.hospital_list, name='hospital_list'),
    path('hospital_requests/', views.hospital_requests_list, name='hospital_requests_list'),
    path('hospital_request/<int:pk>/approve/', views.approve_hospital_request, name='approve_hospital_request'),
    path('hospital_request/<int:pk>/reject/', views.reject_hospital_request, name='reject_hospital_request'),
    path('hospital/add/', views.add_hospital, name='add_hospital'),
    path('hospital/<int:pk>/', views.view_hospital, name='view_hospital'),
    path('hospital/<int:pk>/edit/', views.edit_hospital, name='edit_hospital'),
    path('hospital/<int:pk>/delete/', views.delete_hospital, name='delete_hospital'),
    path('hospital/<int:pk>/toggle_status/', views.toggle_hospital_status, name='toggle_hospital_status'),
    
    # Doctor CRUD
    path('doctors/', views.doctor_list, name='doctor_list'),
    path('doctor/add/', views.add_doctor, name='add_doctor'),
    path('doctor/<int:pk>/', views.view_doctor, name='view_doctor'),
    path('doctor/<int:pk>/edit/', views.edit_doctor, name='edit_doctor'),
    path('doctor/<int:pk>/delete/', views.delete_doctor, name='delete_doctor'),
    
    # Organ CRUD
    path('organs/', views.organ_list, name='organ_list'),
    path('organ/add/', views.add_organ, name='add_organ'),
    path('organ/<int:pk>/edit/', views.edit_organ, name='edit_organ'),
    path('organ/<int:pk>/delete/', views.delete_organ, name='delete_organ'),
    
    # Donor CRUD
    path('donors/', views.donor_list, name='donor_list'),
    path('donor/add/', views.add_donor, name='add_donor'),
    path('donor/<int:pk>/edit/', views.edit_donor, name='edit_donor'),
    path('donor/<int:pk>/delete/', views.delete_donor, name='delete_donor'),
    path('donor/<int:pk>/toggle_status/', views.toggle_donor_status, name='toggle_donor_status'),
    
    # Recipient CRUD
    path('recipients/', views.recipient_list, name='recipient_list'),
    path('recipient/add/', views.add_recipient, name='add_recipient'),
    path('recipient/<int:pk>/edit/', views.edit_recipient, name='edit_recipient'),
    path('recipient/<int:pk>/delete/', views.delete_recipient, name='delete_recipient'),
    path('recipient/<int:pk>/toggle_status/', views.toggle_recipient_status, name='toggle_recipient_status'),
    
    # Certificate Dashboard
    path('certificates/', views.certificate_dashboard, name='certificate_dashboard'),
    
    # Contact management
    path('contacts/', views.contact_list, name='contact_list'),
    path('contact/<int:pk>/delete/', views.delete_contact, name='delete_contact'),

    # Doctor / Hospital Test Case & ML Validation
    path('doctor-test-case/', views.doctor_test_case_view, name='doctor_test_case'),
]