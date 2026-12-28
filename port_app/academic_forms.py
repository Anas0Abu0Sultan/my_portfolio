from decimal import Decimal
from uuid import uuid4
from django import forms
from django.core.exceptions import ValidationError
from .models import AcademicPage, AcademicEntry, AcademicAsset, Project, Experience, Education
from .media import validate_screenshot


class AcademicPageForm(forms.ModelForm):
    revision = forms.IntegerField(widget=forms.HiddenInput)
    submission_token = forms.UUIDField(required=False, initial=uuid4, widget=forms.HiddenInput)

    class Meta:
        model=AcademicPage
        fields=['year','request_en','request_ar','lead_en','lead_ar','description_en','description_ar','cross_link']

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields['year'].label='Academic year'
        self.fields['cross_link'].label='Show the Academic profile link on the professional portfolio'
        self.fields['cross_link'].help_text='Turning this off leaves the separately published academic page shareable.'
        for name,en,ar in [('request','Main request','الطلب الرئيسي'),('lead','Introduction','المقدمة'),('description','Social preview description','وصف معاينة الرابط')]:
            self.fields[name+'_en'].label=en+' · English'
            self.fields[name+'_ar'].label=ar+' · العربية'
            self.fields[name+'_ar'].widget.attrs.update(dir='rtl',lang='ar')


class AcademicEntryForm(forms.ModelForm):
    revision = forms.IntegerField(required=False, widget=forms.HiddenInput)
    submission_token = forms.UUIDField(required=False, initial=uuid4, widget=forms.HiddenInput)
    relevance_en = forms.CharField(label='Programme research relevance · English', required=False, max_length=2000, widget=forms.Textarea(attrs={'rows':3}))
    relevance_ar = forms.CharField(label='صلة البرنامج بالاهتمامات البحثية · العربية', required=False, max_length=2000, widget=forms.Textarea(attrs={'rows':3}))
    class Meta:
        model=AcademicEntry
        exclude=['page','key','kind']
        widgets={'body_en':forms.Textarea(attrs={'rows':5}),'body_ar':forms.Textarea(attrs={'rows':5}),'checked_on':forms.DateInput(attrs={'type':'date'})}

    def __init__(self,*args,page,kind,**kwargs):
        super().__init__(*args,**kwargs)
        self.page=page;self.kind=kind
        for language in ('en','ar'):
            self.fields['relevance_'+language].initial=page.editorial.get('_programme_relevance',{}).get(f'{self.instance.key}:{language}','')
        self.fields['revision'].initial=page.revision
        self.fields['programme'].queryset=page.entries.filter(kind='offer')
        self.fields['programme'].label_from_instance=lambda entry:entry.title_en or entry.title_ar or 'Untitled university programme'
        self.fields['project'].queryset=Project.objects.filter(user_id=page.owner_id)
        self.fields['experience'].queryset=Experience.objects.filter(user_id=page.owner_id)
        self.fields['education'].queryset=Education.objects.filter(user_id=page.owner_id)
        self.fields['asset'].queryset=page.assets.all()
        self.fields['logo'].queryset=page.assets.filter(kind__in=['image','portrait'])
        self.fields['document_cover'].queryset=page.assets.filter(kind='image')
        common={'position','hidden','title_en','title_ar','subtitle_en','subtitle_ar','body_en','body_ar','revision','submission_token'}
        specific={'offer':{'status','asset','logo','budget_complete','country_en','country_ar','intake','amount','currency','period','document_cover','relevance_en','relevance_ar'},'cost':{'programme','amount','currency','period','category','source','checked_on','status'},'award':{'programme','amount','currency','period','category','source','checked_on','status'},'project':{'project'},'work':{'experience'},'evidence':{'education','source','asset','document_cover'},'chapter':set(),'goal':set(),'contact':set(),'commitment':set()}
        for name in list(self.fields):
            if name not in common|specific[kind]: del self.fields[name]
        for name,field in self.fields.items():
            if name.endswith('_ar'): field.widget.attrs.update({'dir':'rtl','lang':'ar'})
        if kind=='offer':
            self.fields['asset'].queryset=page.assets.filter(kind='offer')
            self.fields['title_en'].label='University · English'
            self.fields['subtitle_en'].label='Exact programme name · English'
            self.fields['body_en'].label='Public conditions and funding context · English'
            self.fields['amount'].label='Quoted tuition fees (optional; funding budget is managed separately)'
            self.fields['period'].label='Period covered by quoted fees'
            self.fields['asset'].label='Approved redacted offer document'
            self.fields['hidden'].label='Archived (not publicly displayed after withdrawal)'
        if 'document_cover' in self.fields:self.fields['document_cover'].help_text='Optional manually reviewed image of the document cover. No cover is generated from a private original.'
        for name in ('title','subtitle','body','country'):
            for language,label in (('en','English'),('ar','العربية')):
                key=name+'_'+language
                if key in self.fields:
                    self.fields[key].label=f'{name.replace("body", "Content").title()} · {label}' if language=='en' else {'title':'العنوان','subtitle':'العنوان الفرعي','body':'المحتوى','country':'الدولة'}[name]+' · العربية'
        if kind=='offer':
            self.fields['status'].choices=[('unconditional','Unconditional admission'),('conditional','Conditional admission'),('application','Application / under review')]
            self.fields['title_en'].label='University · English';self.fields['title_ar'].label='الجامعة · العربية'
            self.fields['subtitle_en'].label='Exact programme name · English';self.fields['subtitle_ar'].label='اسم البرنامج الدقيق · العربية'
            self.fields['body_en'].label='Public conditions and funding context · English';self.fields['body_ar'].label='الشروط العامة وسياق التمويل · العربية'
        if kind=='cost':
            self.fields['category'].help_text='Accommodation belongs to living expenses. Add it as a separate, clearly named cost line.'
            self.fields['status'].choices=[('estimate','Estimated cost'),('confirmed','Confirmed cost')]
        if kind=='award':self.fields['status'].choices=[('application','Scholarship application / pending'),('estimate','Estimated funding'),('confirmed','Confirmed scholarship')]

    def save_relevance(self, page, entry):
        if self.kind!='offer':return
        relevance=dict(page.editorial.get('_programme_relevance',{}))
        for language in ('en','ar'):
            field='relevance_'+language
            if field in self.data:
                key=f'{entry.key}:{language}'
                if self.cleaned_data[field]:relevance[key]=self.cleaned_data[field]
                else:relevance.pop(key,None)
        page.editorial={**page.editorial,'_programme_relevance':relevance}

    def clean(self):
        data=super().clean()
        if data.get('amount') is not None and data['amount']<Decimal(0):self.add_error('amount','Use a nonnegative amount.')
        currency=data.get('currency','').upper()
        if currency and (len(currency)!=3 or not currency.isalpha()):self.add_error('currency','Use a three-letter currency code, such as GBP.')
        if 'currency' in data:data['currency']=currency
        if self.kind in ('cost','award') and not data.get('programme'):self.add_error('programme','Choose the offer this line belongs to.')
        if self.kind=='cost' and data.get('status') not in ('confirmed','estimate'):self.add_error('status','Mark this cost as confirmed or estimated.')
        if self.kind=='award' and data.get('status') not in ('confirmed','estimate','application'):self.add_error('status','Distinguish a confirmed award, estimate or application.')
        if data.get('document_cover') and data['document_cover'].kind!='image':self.add_error('document_cover','Choose a reviewed image cover.')
        if self.kind=='offer' and data.get('amount') is not None:
            for key in ('currency','period'):
                if not data.get(key):self.add_error(key,'Specify the currency and period for quoted fees.')
        if self.kind=='offer' and data.get('asset') and data['asset'].kind!='offer':self.add_error('asset','Choose a reviewed offer letter copy.')
        if self.kind=='chapter' and data.get('asset') and data['asset'].kind!='image':self.add_error('asset','Choose a story image.')
        if self.kind=='offer' and data.get('status') not in ('conditional','unconditional','application'):self.add_error('status','Choose an admission status.')
        return data


class AcademicAssetForm(forms.ModelForm):
    reviewed = forms.BooleanField(label='I manually reviewed this public copy: no IDs, application numbers, QR codes, signatures, addresses, passport details, sensitive embedded text or metadata remain. This is not an original private document.')
    submission_token = forms.UUIDField(required=False, initial=uuid4, widget=forms.HiddenInput)
    document_category = forms.ChoiceField(required=False, choices=[('','Use existing file type'),('degree','Degree certificate'),('transcript','Academic transcript'),('ranking','Top 10% / distinction'),('research','Research document'),('supporting','Supporting document')])

    class Meta:
        model=AcademicAsset
        fields=['label','kind','file','alt_en','alt_ar']
        widgets={'file':forms.FileInput(),'alt_ar':forms.TextInput(attrs={'dir':'rtl','lang':'ar'})}

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields['label'].help_text='Use a clear name you can find in the media library.'
        self.fields['kind'].label='Reviewed copy type'
        self.fields['file'].label='Reviewed public copy · maximum 2 MB'
        self.fields['alt_en'].label='Alternative text · English'
        self.fields['alt_ar'].label='النص البديل · العربية'
        if self.instance.pk:
            self.fields['kind'].disabled=True
            self.fields['file'].required=False
            self.fields['file'].help_text='Optional replacement. A new copy is created and only draft attachments are changed.'

    def clean(self):
        data=super().clean();file=data.get('file')
        if file and 'file' in self.files:
            if file.size>2*1024*1024:self.add_error('file','Maximum size is 2 MB.')
            elif data.get('kind') in ('image','portrait'):
                for language in ('en','ar'):
                    if not data.get('alt_'+language):self.add_error('alt_'+language,'Describe this approved image in this language.')
                try:
                    validate_screenshot(file)
                    from PIL import Image
                    from pathlib import Path
                    with Image.open(file) as decoded: image_format=decoded.format
                    allowed={'PNG':('.png',),'JPEG':('.jpg','.jpeg'),'WEBP':('.webp',),'GIF':('.gif',)}
                    if Path(file.name).suffix.lower() not in allowed.get(image_format,()):
                        raise ValidationError('File extension must match its decoded image type.')
                    self.instance.content_type={'PNG':'image/png','JPEG':'image/jpeg','WEBP':'image/webp','GIF':'image/gif'}[image_format]
                    file.seek(0)
                except ValidationError as exc:self.add_error('file',exc)
            else:
                payload=file.read()
                if not file.name.lower().endswith('.pdf') or not payload.startswith(b'%PDF-') or b'%%EOF' not in payload[-2048:] or b'/Type' not in payload:
                    self.add_error('file','Choose a complete PDF public copy.')
                if any(token in payload for token in (b'/JavaScript',b'/JS ',b'/Launch',b'/EmbeddedFile',b'/OpenAction',b'/Encrypt')):
                    self.add_error('file','Active content, attachments and encrypted PDFs are not accepted. Export a flattened public copy.')
                self.instance.content_type='application/pdf'
                file.seek(0)
        return data


from .models import AcademicImage
from django.forms import inlineformset_factory, BaseInlineFormSet


class AcademicImageSelect(forms.Select):
    def create_option(self,name,value,label,selected,index,subindex=None,attrs=None):
        option=super().create_option(name,value,label,selected,index,subindex,attrs)
        if hasattr(value,'instance'):
            from django.urls import reverse
            asset=value.instance
            option['attrs'].update({'data-alt-en':asset.alt_en,'data-alt-ar':asset.alt_ar,'data-preview':reverse('academic_asset',args=[asset.pk])})
        return option


class AcademicImageForm(forms.ModelForm):
    replacement = forms.FileField(required=False, label='Upload / replace image', widget=forms.FileInput(attrs={'accept':'image/png,image/jpeg,image/webp,image/gif'}))
    reviewed = forms.BooleanField(required=False, label='I manually reviewed this public image and its metadata.')
    alt_en = forms.CharField(required=False, max_length=240, label='Alternative text · English')
    alt_ar = forms.CharField(required=False, max_length=240, label='النص البديل · العربية', widget=forms.TextInput(attrs={'dir':'rtl','lang':'ar'}))
    cover = forms.BooleanField(required=False, label='Lead image (first in gallery)')
    legacy = forms.BooleanField(required=False, widget=forms.HiddenInput)
    class Meta:
        model=AcademicImage
        fields=['asset','caption_en','caption_ar','position']
        widgets={'asset':AcademicImageSelect(attrs={'data-library-image':''})}

    def __init__(self,*args,entry=None,available_assets=None,**kwargs):
        super().__init__(*args,**kwargs)
        if entry is not None:self.instance.entry=entry
        if entry is not None and self.initial.get('legacy') and self.initial.get('asset')==entry.asset_id:self.instance.asset=entry.asset
        self.fields['asset'].required=False
        if entry is not None and entry.page_id:
            from django.db.models import Q
            self.fields['asset'].queryset=entry.page.assets.filter(kind='image').filter(Q(approved=True)|Q(pk=self.instance.asset_id))
        else:self.fields['asset'].queryset=AcademicAsset.objects.none()
        if available_assets is not None:
            from django.forms.models import ModelChoiceIteratorValue
            self.fields['asset'].choices=[('','Select a reviewed image')]+[(ModelChoiceIteratorValue(asset.pk,asset),asset.label) for asset in available_assets if asset.approved or asset.pk==self.instance.asset_id]
        if self.instance.asset_id:
            self.fields['alt_en'].initial=self.instance.asset.alt_en
            self.fields['alt_ar'].initial=self.instance.asset.alt_ar
        self.fields['caption_ar'].widget.attrs.update(dir='rtl',lang='ar')
        self.fields['asset'].label='Select an existing library image'
        self.fields['caption_en'].label='Caption · English';self.fields['caption_ar'].label='التعليق · العربية'
        self.fields['position'].label='Display order'

    def clean(self):
        data=super().clean()
        if data.get('DELETE'):return data
        asset=data.get('asset');upload=data.get('replacement')
        if not asset and not upload:
            if self.has_changed():self.add_error('asset','Select a library image or upload a reviewed image.')
            return data
        for language in ('en','ar'):
            key='alt_'+language
            if self.add_prefix(key) not in self.data and asset:data[key]=getattr(asset,key)
        if upload:
            check=AcademicAssetForm({'label':upload.name[:200],'kind':'image','alt_en':data.get('alt_en',''),'alt_ar':data.get('alt_ar',''),'reviewed':data.get('reviewed',False)},{'file':upload})
            if not check.is_valid():
                for key,errors in check.errors.items():
                    target='replacement' if key=='file' else key if key in self.fields else None
                    for error in errors:self.add_error(target,error)
            else:self.upload_content_type=check.instance.content_type
        elif asset and (self.add_prefix('alt_en') in self.data or self.add_prefix('alt_ar') in self.data):
            for key in ('alt_en','alt_ar'):
                if not data.get(key):self.add_error(key,'Describe this image in both languages.')
        return data


class GalleryFormSet(BaseInlineFormSet):
    def get_form_kwargs(self,index):
        if not hasattr(self,'available_assets'):self.available_assets=list(self.instance.page.assets.filter(kind='image').order_by('label','pk'))
        return {**super().get_form_kwargs(index),'entry':self.instance,'available_assets':self.available_assets}

    def clean(self):
        super().clean()
        if any(self.errors):return
        ids=[f.cleaned_data['id'].pk for f in self.forms if f.cleaned_data.get('id')]
        expected=set(self.instance.gallery.values_list('pk',flat=True)) if self.instance.pk else set()
        if set(ids)!=expected or len(ids)!=len(expected):raise ValidationError('Gallery changed or IDs were omitted. Reload before saving.')
        for form in self.forms:
            if form.cleaned_data.get('DELETE'):continue
            asset=form.cleaned_data.get('asset')
            obj=form.cleaned_data.get('id')
            if obj and obj.entry_id!=self.instance.pk:raise ValidationError('Image ID belongs to a different chapter.')
            if asset and asset.page_id!=self.instance.page_id:raise ValidationError('Image belongs to a different page.')
        if sum(bool(f.cleaned_data.get('cover')) for f in self.forms if not f.cleaned_data.get('DELETE'))>1:
            raise ValidationError('Choose one lead image.')


AcademicImageFormSet=inlineformset_factory(AcademicEntry,AcademicImage,form=AcademicImageForm,formset=GalleryFormSet,extra=1,can_delete=True,max_num=20,validate_max=True,absolute_max=60)


COPY_KEYS=('identity','subtitle','location','funding_title','funding_copy','story_title','offers_title','offers_copy','applications','applications_copy','application_under_review','evidence','work','projects','future','contact_title','contact_copy','caption','discuss','view_offers','story_link','publication_intro','publication_title','publication_authors','publication_date','publication_url')

class AcademicCopyForm(forms.Form):
    def __init__(self,*args,page,language,**kwargs):
        super().__init__(*args,**kwargs)
        from .academic_views import LABELS
        defaults=dict(LABELS[language])
        defaults.update(identity='أنس أبو سلطان' if language=='ar' else 'Anas Abusultan',subtitle='مهندس أنظمة حاسوب · باحث في الذكاء الاصطناعي' if language=='ar' else 'Computer Systems Engineer · AI Researcher',publication_intro='نتائج الدراسة خاصة بمجموعة البيانات، وليست تقييمًا للأداء السريري.' if language=='ar' else 'The reported study results are dataset-specific and do not establish clinical performance.')
        from .presentation import profile_evidence
        publications=profile_evidence(page.owner.personal).get('publications',[])
        publication=publications[0] if publications else {}
        defaults.update(publication_title=publication.get('title',''),publication_authors=publication.get('authors',''),publication_date=publication.get('citation',''),publication_url=publication.get('url',''))
        for key in COPY_KEYS:
            self.fields[key]=forms.CharField(label=key.replace('_',' ').title(),required=key not in ('publication_title','publication_authors','publication_date','publication_url','applications','applications_copy','application_under_review'),initial=page.editorial.get(language,{}).get(key,defaults.get(key,'')),widget=forms.Textarea(attrs={'rows':2,'dir':'rtl' if language=='ar' else 'ltr'}),max_length=1500)

    def clean_publication_url(self):
        value=self.cleaned_data.get('publication_url','')
        if value:
            from .presentation import safe_external_url
            if not safe_external_url(value):raise ValidationError('Use a public HTTP or HTTPS publication URL.')
        return value
