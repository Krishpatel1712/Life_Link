from django import forms
from userapp.models import Hospital, Doctor, HospitalOrgan, Organ
from .models import Donor, Recipient

class HospitalForm(forms.ModelForm):
    class Meta:
        model = Hospital
        fields = [
            'name', 'slug', 'image', 'city', 'state', 'address', 'phone', 
            'email', 'website', 'rating', 'established', 'total_beds', 
            'available_beds', 'emergency', 'status', 'description'
        ]
        widgets = {
            'email': forms.EmailInput(attrs={'placeholder': 'e.g. contact@hospital.org'}),
            'website': forms.URLInput(attrs={'placeholder': 'e.g. https://www.hospital.org'}),
            'rating': forms.NumberInput(attrs={'step': '0.1', 'min': '0.0', 'max': '5.0'}),
        }

class DoctorForm(forms.ModelForm):
    class Meta:
        model = Doctor
        fields = [
            'hospital', 'name', 'photo', 'department', 'experience', 
            'qualification', 'phone', 'email'
        ]

class DonorForm(forms.ModelForm):
    organs = forms.ModelMultipleChoiceField(
        queryset=Organ.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False
    )
    class Meta:
        model = Donor
        fields = [
            'full_name', 'photo', 'age', 'gender', 'blood_group', 
            'phone', 'email', 'city', 'organs', 'status'
        ]

class OrganForm(forms.ModelForm):
    class Meta:
        model = HospitalOrgan
        fields = ['hospital', 'organ_name', 'blood_group', 'quantity', 'status']

class RecipientForm(forms.ModelForm):
    class Meta:
        model = Recipient
        fields = ['full_name', 'organ_needed', 'blood_group', 'hospital', 'city', 'phone', 'status']
