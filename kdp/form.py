import requests
from django import forms

from .models import KDPAccount


class AccountKDPForm(forms.ModelForm):
    class Meta:
        model = KDPAccount
        fields = '__all__'
