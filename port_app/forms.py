from django import forms
from . import models
from django.core.exceptions import ValidationError

class Personal_form(forms.ModelForm):
    class Meta:
        model = models.Personal
        fields = '__all__'

class update_personal_info(forms.ModelForm):
    class Meta:
        model = models.Personal
        fields = '__all__'


class update_skills_form(forms.ModelForm):
    class Meta:
        model = models.Skill
        fields = '__all__'

        
    def clean_proficiency(self):
        proficiency = self.cleaned_data.get('proficiency')
        
        # Check if the proficiency is between 80 and 100
        if proficiency is not None and (proficiency < 80 or proficiency > 100):
            raise ValidationError('Proficiency must be between 80 and 100.')
        
        return proficiency