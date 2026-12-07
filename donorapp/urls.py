from django.urls import path
from . import views

app_name = 'donor'

urlpatterns = [
    path('login/', views.donor_login, name='login'),
    path('signup/', views.donor_signup, name='signup'),
    path('', views.dashboard, name='dashboard'),
    path('profile/', views.profile_view, name='profile'),
    path('donate-organ/', views.donate_organ, name='donate_organ'),
    path('donation-status/', views.donation_status, name='donation_status'),
    path('appointments/', views.appointments_view, name='appointments'),
    path('notifications/', views.notifications_view, name='notifications'),
    path('settings/', views.settings_view, name='settings'),
    path('logout/', views.donor_logout, name='logout'),
]
