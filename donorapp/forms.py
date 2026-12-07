from django import forms
from userapp.models import Organ
from .models import Donor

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
