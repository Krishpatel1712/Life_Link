from django.urls import path
from . import views

app_name = 'hospital'

urlpatterns = [
    path('login/', views.hospital_login, name='login'),
    path('signup/', views.hospital_signup, name='signup'),
    path('logout/', views.hospital_logout, name='logout'),
    path('', views.dashboard, name='dashboard'),
    path('donors/', views.donors, name='donors'),
    path('patients/', views.patients, name='patients'),
    
    # Organ Inventory
    path('inventory/', views.organ_inventory, name='organ_inventory'),
    path('inventory/add/', views.add_organ_stock, name='add_organ_stock'),
    path('inventory/update/', views.update_organ_stock, name='update_organ_stock'),
    
    # Organ Requests
    path('requests/', views.organ_requests, name='organ_requests'),
    path('requests/update/', views.update_request_transit, name='update_request_transit'),
    
    # Appointments
    path('appointments/', views.appointments, name='appointments'),
    path('appointments/book/', views.book_appointment, name='book_appointment'),
    path('appointments/complete/<int:pk>/', views.complete_appointment, name='complete_appointment'),
    path('appointments/cancel/<int:pk>/', views.cancel_appointment, name='cancel_appointment'),
    
    # Reports & Settings
    path('test-case/', views.doctor_test_case_redirect, name='test_case'),
    path('reports/', views.reports, name='reports'),
    path('settings/', views.settings_view, name='settings'),
]
