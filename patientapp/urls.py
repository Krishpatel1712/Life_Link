from django.urls import path
from . import views

app_name = 'patient'

urlpatterns = [
    path('login/', views.patient_login, name='login'),
    path('signup/', views.patient_signup, name='signup'),
    path('', views.dashboard, name='dashboard'),
    path('profile/', views.profile_view, name='profile'),
    path('request-organ/', views.request_organ, name='request_organ'),
    path('request-status/', views.request_status, name='request_status'),
    path('appointments/', views.appointments_view, name='appointments'),
    path('notifications/', views.notifications_view, name='notifications'),
    path('settings/', views.settings_view, name='settings'),
    path('logout/', views.patient_logout, name='logout'),
]
