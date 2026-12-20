from django import forms
from . import models
from django.core.exceptions import ValidationError


class ContactForm(forms.Form):
    name = forms.CharField(max_length=120, label='Your name', widget=forms.TextInput(attrs={'autocomplete': 'name', 'placeholder': 'Full name'}))
    email = forms.EmailField(max_length=254, label='Email address', widget=forms.EmailInput(attrs={'autocomplete': 'email', 'placeholder': 'you@organization.com'}))
    phone = forms.CharField(max_length=40, required=False, label='Phone (optional)', widget=forms.TextInput(attrs={'type': 'tel', 'autocomplete': 'tel'}))
    project = forms.CharField(max_length=160, required=False, label='Organization / project (optional)')
    subject = forms.CharField(max_length=200, widget=forms.TextInput(attrs={'placeholder': 'An opportunity, collaboration or question'}))
    message = forms.CharField(max_length=10000, widget=forms.Textarea(attrs={'rows': 4, 'placeholder': 'Tell me a little about your inquiry…'}))

    def clean_subject(self):
        value = self.cleaned_data['subject']
        if '\r' in value or '\n' in value:
            raise ValidationError('Please use a single line for the subject.')
        return value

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

class education_form(forms.ModelForm):
    class Meta:
        model = models.Education
        fields = '__all__'



class Experience_Form(forms.ModelForm):
    class Meta:
        model = models.Experience
        fields = '__all__'
        widgets = {
            'link': forms.TextInput(attrs={'placeholder': 'Enter a valid URL (optional)'}),
        }
        help_texts = {
            'link': 'If applicable, add a URL for more details about this experience.',
        }

from django.core.exceptions import ValidationError
from django import forms

def validate_image_size(value):
    filesize = value.size
    max_size = 2 * 1024 * 1024  # 2MB in bytes
    if filesize > max_size:
        raise ValidationError("The maximum file size that can be uploaded is 2MB")

class Project_Form(forms.ModelForm):
    class Meta:
        model = models.Project
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['cover_image'].validators.append(validate_image_size)

class Project_Image_Form(forms.ModelForm):
    class Meta:
        model = models.ProjectImage
        exclude = ['project']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['image'].validators.append(validate_image_size)


class Service_Form(forms.ModelForm):
    class Meta:
        model = models.Service
        fields = '__all__'


class Can_Do_Form(forms.ModelForm):
    class Meta:
        model = models.Can_Do
        exclude = ['service'] # عشان رح ابعتها من الفيو تبع السيرفيزس مش رح اخليه يدخلها
