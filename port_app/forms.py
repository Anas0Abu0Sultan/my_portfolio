from django import forms
from . import models

class Personal_form(forms.ModelForm):
    class Meta:
        model = models.Personal
        fields = '__all__'

