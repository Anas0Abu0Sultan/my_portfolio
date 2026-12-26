from decimal import Decimal
from django import forms
from django.core.exceptions import ValidationError
from .models import AcademicPage, AcademicEntry, AcademicAsset, Project, Experience, Education
from .media import validate_screenshot


class AcademicPageForm(forms.ModelForm):
    revision = forms.IntegerField(widget=forms.HiddenInput)

    class Meta:
        model=AcademicPage
        fields=['year','request_en','request_ar','lead_en','lead_ar','description_en','description_ar','cross_link']


class AcademicEntryForm(forms.ModelForm):
    class Meta:
        model=AcademicEntry
        exclude=['page','key','kind']
        widgets={'body_en':forms.Textarea(attrs={'rows':5}),'body_ar':forms.Textarea(attrs={'rows':5}),'checked_on':forms.DateInput(attrs={'type':'date'})}

    def __init__(self,*args,page,kind,**kwargs):
        super().__init__(*args,**kwargs)
        self.page=page;self.kind=kind
        self.fields['programme'].queryset=page.entries.filter(kind='offer')
        self.fields['project'].queryset=Project.objects.filter(user_id=page.owner_id)
        self.fields['experience'].queryset=Experience.objects.filter(user_id=page.owner_id)
        self.fields['education'].queryset=Education.objects.filter(user_id=page.owner_id)
        self.fields['asset'].queryset=page.assets.all()
        self.fields['logo'].queryset=page.assets.filter(kind__in=['image','portrait'])
        self.fields['document_cover'].queryset=page.assets.filter(kind='image')
        common={'position','hidden','title_en','title_ar','subtitle_en','subtitle_ar','body_en','body_ar'}
        specific={'offer':{'status','asset','logo','budget_complete','country_en','country_ar','intake','amount','currency','period','document_cover'},'cost':{'programme','amount','currency','period','category','source','checked_on','status'},'award':{'programme','amount','currency','period','category','source','checked_on','status'},'project':{'project'},'work':{'experience'},'evidence':{'education','source','asset','document_cover'},'chapter':set(),'goal':set(),'contact':set(),'commitment':set()}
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

    class Meta:
        model=AcademicAsset
        fields=['label','kind','file','alt_en','alt_ar']

    def clean(self):
        data=super().clean();file=data.get('file')
        if file:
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


class AcademicImageForm(forms.ModelForm):
    class Meta:
        model=AcademicImage
        fields=['asset','caption_en','caption_ar','position']

    def __init__(self,*args,entry=None,**kwargs):
        super().__init__(*args,**kwargs)
        if entry is not None:self.instance.entry=entry
        if self.instance.entry_id:
            self.fields['asset'].queryset=self.instance.entry.page.assets.filter(kind='image',approved=True)
        else:self.fields['asset'].queryset=AcademicAsset.objects.none()


class GalleryFormSet(BaseInlineFormSet):
    def get_form_kwargs(self,index):
        return {**super().get_form_kwargs(index),'entry':self.instance}

    def clean(self):
        super().clean()
        if any(self.errors):return
        ids=[f.cleaned_data['id'].pk for f in self.forms if f.cleaned_data.get('id')]
        expected=set(self.instance.gallery.values_list('pk',flat=True))
        if set(ids)!=expected or len(ids)!=len(expected):raise ValidationError('Gallery changed or IDs were omitted. Reload before saving.')
        for form in self.forms:
            asset=form.cleaned_data.get('asset')
            obj=form.cleaned_data.get('id')
            if obj and obj.entry_id!=self.instance.pk:raise ValidationError('Image ID belongs to a different chapter.')
            if asset and asset.page_id!=self.instance.page_id:raise ValidationError('Image belongs to a different page.')


AcademicImageFormSet=inlineformset_factory(AcademicEntry,AcademicImage,form=AcademicImageForm,formset=GalleryFormSet,extra=1,can_delete=True,max_num=20,validate_max=True)


COPY_KEYS=('identity','subtitle','location','funding_title','funding_copy','story_title','offers_title','offers_copy','evidence','work','projects','future','contact_title','contact_copy','caption','discuss','view_offers','story_link','publication_intro','publication_title','publication_authors','publication_date','publication_url')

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
            self.fields[key]=forms.CharField(label=key.replace('_',' ').title(),required=key not in ('publication_title','publication_authors','publication_date','publication_url'),initial=page.editorial.get(language,{}).get(key,defaults.get(key,'')),widget=forms.Textarea(attrs={'rows':2,'dir':'rtl' if language=='ar' else 'ltr'}),max_length=1500)

    def clean_publication_url(self):
        value=self.cleaned_data.get('publication_url','')
        if value:
            from .presentation import safe_external_url
            if not safe_external_url(value):raise ValidationError('Use a public HTTP or HTTPS publication URL.')
        return value
