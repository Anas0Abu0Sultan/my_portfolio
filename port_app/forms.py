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
        exclude = ['user']

class update_personal_info(forms.ModelForm):
    class Meta:
        model = models.Personal
        exclude = ['user']


class update_skills_form(forms.ModelForm):
    class Meta:
        model = models.Skill
        exclude = ['user']


    def clean_proficiency(self):
        proficiency = self.cleaned_data.get('proficiency')

        # Check if the proficiency is between 80 and 100
        if proficiency is not None and (proficiency < 80 or proficiency > 100):
            raise ValidationError('Proficiency must be between 80 and 100.')

        return proficiency

class education_form(forms.ModelForm):
    class Meta:
        model = models.Education
        exclude = ['user']



class Experience_Form(forms.ModelForm):
    class Meta:
        model = models.Experience
        exclude = ['user']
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
        exclude = ['user']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['cover_image'].validators.append(validate_screenshot)

class Project_Image_Form(forms.ModelForm):
    class Meta:
        model = models.ProjectImage
        fields = ['image', 'caption', 'alt_text', 'position', 'is_cover']
        widgets = {'image': forms.FileInput()}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['image'].validators.append(validate_image_size)
        self.fields['image'].required = not bool(self.instance.pk)

    def has_changed(self):
        changes = set(self.changed_data)
        if not self.instance.pk and changes <= {'position'}:
            return False
        return bool(changes)


class Service_Form(forms.ModelForm):
    class Meta:
        model = models.Service
        exclude = ['user']


class Can_Do_Form(forms.ModelForm):
    class Meta:
        model = models.Can_Do
        exclude = ['service'] # عشان رح ابعتها من الفيو تبع السيرفيزس مش رح اخليه يدخلها


from .media import validate_screenshot
from django.forms import BaseInlineFormSet, inlineformset_factory


class ScopedImageFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return
        existing = set(self.instance.images.values_list('pk', flat=True))
        supplied = []
        for form in self.forms:
            obj = form.cleaned_data.get('id')
            if obj:
                if obj.project_id != self.instance.pk:
                    raise ValidationError('An image does not belong to this project. Reload and retry.')
                supplied.append(obj.pk)
        if set(supplied) != existing or len(supplied) != len(existing):
            raise ValidationError('The gallery changed or image IDs are missing. Reload before saving. No images were removed.')
        retained = [f for f in self.forms if f.cleaned_data and not f.cleaned_data.get('DELETE') and (f.cleaned_data.get('image') or f.instance.pk)]
        if len(retained) > 30:
            raise ValidationError('A project may have at most 30 screenshots.')
        if sum(bool(f.cleaned_data.get('is_cover')) for f in retained) > 1:
            raise ValidationError('Choose only one cover image.')


ProjectImageFormSet = inlineformset_factory(models.Project, models.ProjectImage, form=Project_Image_Form, formset=ScopedImageFormSet, extra=1, can_delete=True, max_num=30, validate_max=True, absolute_max=60)
