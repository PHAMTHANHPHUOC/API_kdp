from django import forms

from .models import FingerBrowser


class FingerForm(forms.ModelForm):
    class Meta:
        model = FingerBrowser
        fields = '__all__'

