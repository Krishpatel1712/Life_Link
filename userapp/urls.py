from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    path('donation/', views.donation, name='donation'),
    path('hospitals/', views.hospitals, name='hospitals'),
    path('hospital/<int:hospital_id>/', views.hospital_detail, name='hospital_detail'),
    path('patient/', views.patient_portal, name='patient_portal'),
    path('order_organ_ajax/', views.order_organ_ajax, name='order_organ_ajax'),
    path('tracking/', views.tracking_view, name='tracking'),
    path('tracking/<str:tracking_id>/', views.tracking_view, name='tracking_status'),
    path('hospital_panel/', views.hospital_panel, name='hospital_panel'),
    path('certificate/<str:donation_id>/', views.certificate_view, name='certificate_view'),
    path('issue_donation_id/', views.issue_donation_id, name='issue_donation_id'),
    path('login/', views.login_view, name='login'),
    path('signup/', views.signup_view, name='signup'),
    path('logout/', views.logout_view, name='logout'),
]




