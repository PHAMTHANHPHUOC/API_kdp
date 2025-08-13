from django import forms
from .models import FService


class ServiceForm(forms.ModelForm):
    class Meta:
        model = FService
        fields = "__all__"
        exclude = ("created_at", "modified_at", "password", "configs")
