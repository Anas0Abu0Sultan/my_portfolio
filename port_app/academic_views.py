from uuid import uuid4
from urllib.parse import urlencode, quote
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.http import Http404, FileResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from .ownership import public_personal, require_owner
from .forms import ContactForm
from .media import available_file
from .academic_previews import is_pdf
from .models import Personal, AcademicPage, AcademicEntry, AcademicAsset
from .academic import setup_page, draft_snapshot, inherited, publish, funding_for
from .presentation import profile_evidence
from .academic_forms import AcademicPageForm, AcademicEntryForm, AcademicAssetForm
from .academic_dashboard import dashboard_context, section_for, ADMISSIONS
from .academic_editor import touch, submitted, check_revision, gallery_formset, save_gallery, cleanup_uploads, reset_failed_gallery, store_copy, clone_copy, admin_metadata


def editor_render(request, template, context):
    response=render(request,template,context)
    response['X-Robots-Tag']='noindex, nofollow'
    if request.method=='POST' and request.headers.get('X-Requested-With')=='XMLHttpRequest':
        return JsonResponse({'ok':False,'html':response.content.decode()},status=400)
    return response


def editor_done(request, url, message='Draft saved. Publish when both languages and public copies are ready.'):
    messages.success(request,message)
    if request.headers.get('X-Requested-With')=='XMLHttpRequest':return JsonResponse({'ok':True,'redirect':url})
    return redirect(url)


LABELS = {
'en':dict(portfolio='← Portfolio',funding='Funding',story='Story',offers='Offers',impact='Impact',contact='Contact',discuss='Discuss sponsorship',view_offers='View my offers',location='Gaza, Palestine',year='Academic year',story_link='Read my story ↓',offer_count='published university offers · admission is separate from funding',funding_title='Where funding would help',funding_copy='I’m looking for support with the costs of graduate study. Each programme has its own budget; alternative universities are never added together. An introduction to a suitable funding programme would also help.',choose='Choose a programme',show='Show programme',incomplete='I welcome support towards this programme. Please get in touch to discuss the costs and funding options.',gap='Remaining funding gap',costs='Programme costs',awards='Funding and applications',none='No published costs yet.',story_title='The work that brought me here',offers_title='An offer is a beginning.',offers_copy='Admission, funding and enrolment are separate. These offers do not imply a funded place.',details='Programme details',close='Close',verification='Request verification',letter='View redacted offer letter',evidence='Academic evidence',work='Work with a practical purpose',projects='Selected work',full_project='Read the technical case study ↗',research='Research on the portfolio ↗',experience='Full professional experience ↗',future='After the degree',future_label='Proposed future work',contact_title='Let’s discuss the next step.',contact_copy='A conversation about funding, an introduction, or a request to verify a record is welcome. There is no payment collection on this page.',copy='Copy email',print='Print sponsor summary',cv='Academic CV ↓',no_offers='University offers will appear here after review.',unconditional='Unconditional admission',conditional='Conditional admission',application='Application',estimate='Estimate',confirmed='Confirmed',budget='Budget details',checked='Checked',source='Source',caption='Software, records and the people who use them.',preview='Private draft preview · not published',accountability='Accountability'),
'ar':dict(portfolio='← الملف المهني',funding='التمويل',story='قصتي',offers='القبول الجامعي',impact='الأثر',contact='تواصل',discuss='مناقشة دعم الدراسة',view_offers='عروض القبول الجامعي',location='غزة، فلسطين',year='العام الأكاديمي',story_link='اقرأ قصتي ↓',offer_count='عروض قبول جامعي منشورة · القبول مستقل عن التمويل',funding_title='كيف يساعدني التمويل',funding_copy='أبحث عن دعم لتكاليف الدراسات العليا. لكل برنامج ميزانيته المستقلة، ولا تُجمع تكاليف الجامعات البديلة معًا. ويسعدني أيضًا التعريف ببرنامج تمويل مناسب.',choose='اختر البرنامج',show='عرض البرنامج',incomplete='أرحب بدعم دراستي في هذا البرنامج. يسعدني التواصل لمناقشة التكاليف وفرص التمويل.',gap='الفجوة التمويلية المتبقية',costs='تكاليف البرنامج',awards='التمويل والطلبات',none='لم تُنشر تكاليف بعد.',story_title='العمل الذي قادني إلى هذه الخطوة',offers_title='القبول بداية الطريق.',offers_copy='القبول والتمويل والالتحاق أمور مستقلة. لا تعني هذه العروض الحصول على مقعد مموّل.',details='تفاصيل البرنامج',close='إغلاق',verification='طلب التحقق',letter='عرض نسخة من خطاب القبول منقّحة للنشر',evidence='شواهد أكاديمية',work='خبرة مرتبطة باحتياجات عملية',projects='أعمال مختارة',full_project='قراءة تفاصيل المشروع التقنية ↗',research='البحث العلمي في الملف المهني ↗',experience='الخبرات المهنية كاملة ↗',future='بعد الماجستير',future_label='عمل مستقبلي مقترح',contact_title='لنتحدث عن الخطوة التالية.',contact_copy='أرحب بمناقشة التمويل أو التعريف بجهة مناسبة أو طلب التحقق من وثيقة. لا تُجمع أي مدفوعات من خلال هذه الصفحة.',copy='نسخ البريد الإلكتروني',print='طباعة ملخص لجهة الدعم',cv='السيرة الأكاديمية ↓',no_offers='ستظهر عروض القبول هنا بعد مراجعتها.',unconditional='قبول غير مشروط',conditional='قبول مشروط',application='طلب قيد التقديم',estimate='تقديري',confirmed='مؤكّد',budget='تفاصيل الميزانية',checked='تاريخ التحقق',source='المصدر',caption='البرمجيات والسجلات والأشخاص الذين يستخدمونها.',preview='معاينة مسودة خاصة · غير منشورة',accountability='المتابعة والمساءلة')}


LABELS['en'].update(applications='Pending applications',applications_copy='These applications are under review. They are not offers of admission or scholarships.',application_under_review='Application under review')
LABELS['ar'].update(applications='طلبات قيد المراجعة',applications_copy='هذه الطلبات قيد المراجعة، ولا تعني الحصول على قبول جامعي أو منحة دراسية.',application_under_review='طلب قيد المراجعة')
LABELS['en'].update(future='Future research',documents='Reviewed documents',relevance='Research relevance',programme_funding='Programme funding',compatible_awards='Confirmed compatible scholarships',award_restrictions='Restricted awards apply only to their eligible expenses; scholarship applications are not secured funding.')
LABELS['ar'].update(future='البحث المستقبلي',documents='وثائق معتمدة للنشر',relevance='الصلة بالاهتمامات البحثية',programme_funding='تمويل هذا البرنامج',compatible_awards='منح مؤكدة متوافقة مع البرنامج',award_restrictions='تُطبّق المنح المقيّدة على المصروفات المؤهلة فقط؛ وطلبات المنح لا تعني الحصول على تمويل.')

def owner_personal(request):
    # This preserves the existing single-profile routing rule.
    return require_owner(request)


@login_required
@never_cache
def dashboard(request):
    personal=owner_personal(request)
    page=setup_page(request.user)
    form=None
    if request.method=='POST':
        try:
            with transaction.atomic():
                locked=AcademicPage.objects.select_for_update().get(pk=page.pk)
                if request.POST.get('action')=='unpublish':
                    locked.published=False;locked.save(update_fields=['published']);touch(locked)
                    return editor_done(request,reverse('academic_dashboard')+'?section=settings','Page unpublished. Public pages and evidence are unavailable.')
                form=AcademicPageForm(request.POST,instance=locked)
                if form.is_valid():
                    token=form.cleaned_data.get('submission_token')
                    if submitted(locked,token):return editor_done(request,request.get_full_path(),'This submission was already saved.')
                    check_revision(locked,form.cleaned_data['revision'])
                    page=form.save();touch(page,token)
                    if request.POST.get('action')=='publish':publish(page,personal,request.user)
                    return editor_done(request,request.get_full_path(),'Published the reviewed draft snapshot.' if request.POST.get('action')=='publish' else 'Draft saved. The published page is unchanged.')
        except ValidationError as exc:
            form.add_error(None,exc)
        page.refresh_from_db()
    if form is None:form=AcademicPageForm(instance=page,initial={'revision':page.revision})
    context=dashboard_context(request,page,'personal' if form.errors else None)
    context.update(page_form=form,save_form_id='admin-editor' if context['section'] in ('personal','settings') else 'publication-form')
    return editor_render(request,'academic/dashboard.html',context)


@login_required
@never_cache
def entry_edit(request,kind,entry_id=None):
    personal=owner_personal(request);page=setup_page(request.user)
    if kind not in dict(AcademicEntry.KINDS):raise Http404
    entry=get_object_or_404(AcademicEntry,page=page,pk=entry_id,kind=kind) if entry_id else AcademicEntry(page=page,kind=kind,key=uuid4().hex)
    initial={}
    if not entry_id:
        if kind=='offer':initial['status']='application' if request.GET.get('status')=='application' else 'conditional'
        if kind=='cost':initial['status']='estimate'
        if kind=='award':initial['status']='application'
        if kind=='cost' and request.GET.get('expense')=='accommodation':initial.update(category='living',title_en='Accommodation',title_ar='السكن')
    form=AcademicEntryForm(request.POST if request.method=='POST' else None,instance=entry,page=page,kind=kind,initial=initial)
    has_gallery=kind in ('chapter','work')
    manage_gallery=has_gallery and (request.method!='POST' or 'gallery-TOTAL_FORMS' in request.POST)
    formset=gallery_formset(entry,request.POST if request.method=='POST' and manage_gallery else None,request.FILES if request.method=='POST' and manage_gallery else None) if has_gallery else None
    written=[];was_new=not entry.pk;action_errors=[]
    if request.method=='POST':
        action=request.POST.get('action','save')
        try:
            if action in ('hide','remove','restore','archive','defaults','status') and entry.pk:
                with transaction.atomic():
                    locked=AcademicPage.objects.select_for_update().get(pk=page.pk)
                    revision=form.fields['revision'].clean(request.POST.get('revision'))
                    check_revision(locked,revision)
                    if action=='defaults':
                        for name in inherited(entry):setattr(entry,name,'')
                    elif action=='status':
                        if kind!='offer' or request.POST.get('status') not in (*ADMISSIONS,'application'):raise ValidationError('Choose a conditional admission, unconditional admission or application.')
                        entry.status=request.POST['status']
                    else:
                        entry.hidden=action!='restore'
                    entry.save()
                    if kind=='offer' and entry.hidden:
                        from .academic import withdraw_offer_snapshot
                        withdraw_offer_snapshot(locked,entry.pk)
                    touch(locked)
                return editor_done(request,reverse('academic_dashboard')+'?section='+section_for(entry),'Draft item updated. Archived offers are withdrawn immediately; restored items require Publish.')
            valid=form.is_valid()
            gallery_valid=formset.is_valid() if manage_gallery else True
            if valid and gallery_valid:
                with transaction.atomic():
                    locked=AcademicPage.objects.select_for_update().get(pk=page.pk)
                    token=form.cleaned_data.get('submission_token')
                    if submitted(locked,token):return editor_done(request,reverse('academic_dashboard')+'?section='+section_for(entry),'This submission was already saved.')
                    check_revision(locked,form.cleaned_data.get('revision'))
                    entry=form.save()
                    form.save_relevance(locked,entry)
                    if manage_gallery:save_gallery(formset,entry,request.user,written)
                    if kind=='offer' and entry.hidden:
                        from .academic import withdraw_offer_snapshot
                        withdraw_offer_snapshot(locked,entry.pk)
                    touch(locked,token)
                return editor_done(request,reverse('academic_entry_edit',args=[kind,entry.pk]))
        except PermissionDenied:
            cleanup_uploads(written);raise
        except ValidationError as exc:
            cleanup_uploads(written);reset_failed_gallery(formset)
            if action in ('hide','remove','restore','archive','defaults','status'):action_errors=exc.messages
            else:form.add_error(None,exc)
        except Exception:
            import logging
            logging.getLogger(__name__).exception('Academic draft save rolled back')
            cleanup_uploads(written);reset_failed_gallery(formset)
            form.add_error(None,'Save failed. Your text edits are retained and stored images are unchanged. Re-select new files and retry.')
        if was_new:entry.pk=None;entry._state.adding=True
        page.refresh_from_db()
        if action_errors:
            entry.refresh_from_db()
            form=AcademicEntryForm(instance=entry,page=page,kind=kind)
    context=dashboard_context(request,page,section_for(entry))
    context.update(form=form,entry=entry,formset=formset,defaults=inherited(entry),save_form_id='admin-editor',action_errors=action_errors)
    return editor_render(request,'academic/entry.html',context)


@login_required
@never_cache
def asset_edit(request,asset_id=None):
    personal=owner_personal(request);page=setup_page(request.user)
    if not request.user.has_perm('port_app.publish_public_evidence'):raise PermissionDenied
    asset=get_object_or_404(AcademicAsset,pk=asset_id,page=page) if asset_id else None
    form=AcademicAssetForm(request.POST if request.method=='POST' else None,request.FILES or None,instance=asset)
    if asset:form.fields['document_category'].initial=admin_metadata(page).get('asset_categories',{}).get(str(asset.pk),'')
    written=[]
    if request.method=='POST' and form.is_valid():
        try:
            with transaction.atomic():
                locked=AcademicPage.objects.select_for_update().get(pk=page.pk)
                data=form.cleaned_data;token=data.get('submission_token')
                if submitted(locked,token):return editor_done(request,reverse('academic_dashboard')+'?section=media','This upload was already saved.')
                values={key:data[key] for key in ('label','kind','alt_en','alt_ar')}
                if request.FILES.get('file'):
                    new=store_copy(locked,content=data['file'],content_type=form.instance.content_type,written=written,**values)
                else:
                    original=get_object_or_404(AcademicAsset,pk=asset_id,page=locked)
                    new=clone_copy(original,written,approved=True,**values)
                if asset_id:
                    for field in ('asset','logo','document_cover'):locked.entries.filter(**{field+'_id':asset_id}).update(**{field:new})
                    from .models import AcademicImage
                    AcademicImage.objects.filter(entry__page=locked,asset_id=asset_id).update(asset=new)
                metadata=admin_metadata(locked)
                if data.get('document_category'):
                    categories=dict(metadata.get('asset_categories',{}));categories[str(new.pk)]=data['document_category'];metadata['asset_categories']=categories
                    locked.editorial={**locked.editorial,'_dashboard':metadata}
                touch(locked,token)
            return editor_done(request,reverse('academic_dashboard')+'?section='+('media' if new.kind in ('image','portrait') else 'documents'),'Reviewed copy saved privately. Draft links updated; the previous published copy is retained until Publish.')
        except Exception:
            import logging
            logging.getLogger(__name__).exception('Academic copy save rolled back')
            cleanup_uploads(written)
            form.add_error(None,'Upload failed. Re-select the file and retry; no existing file was changed.')
            page.refresh_from_db()
    context=dashboard_context(request,page,'media' if not asset or asset.kind in ('image','portrait') else 'documents')
    context.update(form=form,asset=asset,save_form_id='admin-editor')
    return editor_render(request,'academic/asset.html',context)


@login_required
@never_cache
def asset_revoke(request,asset_id):
    owner_personal(request)
    asset=get_object_or_404(AcademicAsset,pk=asset_id,page__owner=request.user)
    if request.method!='POST':raise Http404
    with transaction.atomic():
        page=AcademicPage.objects.select_for_update().get(pk=asset.page_id)
        asset.approved=False;asset.save(update_fields=['approved']);touch(page)
    return redirect(reverse('academic_dashboard')+'?section=media')


def localize(snapshot,lang):
    items=[]
    for raw in snapshot.get('entries',[]):
        item=dict(raw)
        for field in ('title','subtitle','body','country','relevance'):item[field]=item.get(field+'_'+lang) or item.get(field+'_en','')
        item['category_label'] = ({'tuition':'الرسوم الدراسية','living':'المعيشة','travel':'السفر','visa':'التأشيرة','other':'أخرى','':'غير مقيّد'} if lang=='ar' else {'tuition':'Tuition','living':'Living expenses','travel':'Travel','visa':'Visa','other':'Other','':'Unrestricted'}).get(item.get('category',''),'')
        item['status_label']=LABELS[lang].get(item.get('status'),item.get('status',''))
        items.append(item)
    return items


@never_cache
def public_page(request,lang='en',preview=False,contact_form_override=None):
    personal=public_personal()
    if personal is None:raise Http404
    if preview:
        if not request.user.is_authenticated:return redirect(reverse('login')+'?'+urlencode({'next':request.get_full_path()}))
        if request.user.pk!=personal.user_id:raise Http404
        page=setup_page(request.user);snapshot=draft_snapshot(page,personal)
    else:
        page=get_object_or_404(AcademicPage,owner_id=personal.user_id,published=True)
        snapshot=page.snapshot
    entries=localize(snapshot,lang)
    groups={kind:[e for e in entries if e['kind']==kind] for kind,_ in AcademicEntry.KINDS}
    offers=[entry for entry in groups['offer'] if entry.get('status') in ADMISSIONS]
    applications=[entry for entry in groups['offer'] if entry.get('status')=='application']
    groups['offer']=offers
    selected_id=request.POST.get('programme') if contact_form_override is not None else request.GET.get('programme')
    selected=next((e for e in offers if str(e['id'])==selected_id),offers[0] if offers else None)
    budget=funding_for(selected,entries) if selected else {'complete':False,'costs':[],'awards':[]}
    assets={a.pk:a for a in page.assets.filter(approved=True) if available_file(a.file)}
    for item in entries:
        asset=assets.get(item.get('asset'))
        item['asset_url']=reverse('academic_asset',args=[asset.pk]) if asset else ''
        item['asset_kind']=asset.kind if asset else ''
        logo=assets.get(item.get('logo'));item['logo_url']=reverse('academic_asset',args=[logo.pk])+'?variant=thumbnail' if logo else ''
        cover=assets.get(item.get('document_cover'))
        item['cover_url']=reverse('academic_asset',args=[cover.pk])+'?variant=thumbnail' if cover and cover.kind=='image' else ''
        item['cover_full_url']=reverse('academic_asset',args=[cover.pk]) if cover and cover.kind=='image' else ''
        item['cover_alt']=(cover.alt_ar if lang=='ar' else cover.alt_en) if cover else ''
        item['asset_thumbnail_url']=item['asset_url']+'?variant=thumbnail' if asset and asset.kind in ('image','portrait') else ''
        item['asset_pdf']=bool(asset and is_pdf(asset))
        pdf_thumbnail=item['asset_url']+'?variant=thumbnail' if item['asset_pdf'] and available_file(asset.thumbnail) else ''
        item['document_preview_url']=item['cover_url'] or pdf_thumbnail or item['asset_thumbnail_url']
        item['document_preview_alt']=item['cover_alt'] or ((asset.alt_ar if lang=='ar' else asset.alt_en) if asset else '') or item['title']
        item['document_preview_full_url']=item['asset_url']+'?view=1' if item['asset_pdf'] else item['cover_full_url'] or item['asset_url']
        gallery=[]
        for image in item.get('gallery',[]):
            copy=assets.get(image['asset'])
            if copy:
                url=reverse('academic_asset',args=[copy.pk])
                gallery.append({'url':url,'thumbnail_url':url+'?variant=thumbnail','caption':image.get('caption_'+lang,''),'alt':image.get('alt_'+lang,copy.alt_ar if lang=='ar' else copy.alt_en)})
        item['gallery']=gallery
        item['asset_alt']=(asset.alt_ar if lang=='ar' else asset.alt_en) if asset else ''
    # A CV/portrait is public only when explicitly attached to a visible evidence entry.
    attached={e.get('asset') for e in entries}
    cv=next((a for a in assets.values() if a.kind=='cv' and a.pk in attached),None)
    portrait=next((a for a in assets.values() if a.kind=='portrait' and a.pk in attached),None)
    labels=dict(LABELS[lang])
    labels.update(snapshot.get('editorial',{}).get(lang,{}))
    for key in ('application_under_review','applications'):
        if not labels.get(key):labels[key]=LABELS[lang][key]
    from .presentation import safe_external_url
    if labels.get('publication_url'):labels['publication_url']=safe_external_url(labels['publication_url'])
    labels.setdefault('identity','أنس أبو سلطان' if lang=='ar' else 'Anas Abusultan')
    labels.setdefault('subtitle','مهندس أنظمة حاسوب · باحث في الذكاء الاصطناعي' if lang=='ar' else 'Computer Systems Engineer · AI Researcher')
    labels.setdefault('read_more','اقرأ المزيد' if lang=='ar' else 'Read more')
    labels.setdefault('publication_intro','نتائج الدراسة خاصة بمجموعة البيانات، ولا تمثل تقييمًا سريريًا.' if lang=='ar' else 'The reported results are dataset-specific and do not establish clinical performance.')
    labels.setdefault('send','إرسال الاستفسار' if lang=='ar' else 'Send enquiry')
    labels.setdefault('sent','شكرًا، تم إرسال رسالتك.' if lang=='ar' else 'Thank you. Your message has been sent.')
    intro_words=snapshot.get('lead_'+lang,'').split()
    import re
    boundaries=[i+1 for i,w in enumerate(intro_words[:40]) if re.search(r'[.!؟。]$',w)]
    intro_cut=boundaries[-1] if boundaries and boundaries[-1]>=15 else min(40,len(intro_words))
    evidence={e['key']:e for e in groups['evidence']}
    highlights=[{'value':evidence[k]['title'],'label':evidence[k]['body']} for k in ('average','ranking') if k in evidence]
    publication_count=len(snapshot.get('publications',[]))
    highlights += [{'value':str(len(offers)),'label':('قبول جامعي' if lang=='ar' else 'Offer') if len(offers)==1 else labels['offers']},{'value':str(publication_count),'label':('بحث منشور' if publication_count==1 else 'أبحاث منشورة') if lang=='ar' else ('Publication' if publication_count==1 else 'Publications')}]
    profile=snapshot.get('profile',{})
    from types import SimpleNamespace
    public_profile=personal if preview else SimpleNamespace(name=profile.get('name',''),email=profile.get('email',''))
    saved_portrait=personal.image if preview else personal._meta.get_field('image').attr_class(personal,personal._meta.get_field('image'),profile.get('portrait',''))
    context=dict(intro=' '.join(intro_words[:intro_cut]),intro_tail=' '.join(intro_words[intro_cut:]),highlights=highlights,contact_form=contact_form_override if contact_form_override is not None else ContactForm(initial={'subject':'Master’s sponsorship '+snapshot.get('year',''),'project':selected['subtitle'] if selected else ''}),contact_success=request.GET.get('sent')=='1',portrait_image=saved_portrait if available_file(saved_portrait) else '',personal_info=public_profile,snapshot=snapshot,lang=lang,rtl=lang=='ar',labels=labels,preview=preview,groups=groups,offers=offers,selected_offer=selected,budget=budget,lead=snapshot.get('lead_'+lang),request_text=snapshot.get('request_'+lang),meta_description=snapshot.get('description_'+lang),social_links=snapshot.get('social_links',[]) if not preview else profile_evidence(personal).get('social_links',[]),academic_cv=reverse('academic_asset',args=[cv.pk]) if cv else '',academic_portrait=reverse('academic_asset',args=[portrait.pk]) if portrait else '',contact_subject='Master’s sponsorship '+snapshot.get('year','')+' — '+(selected['subtitle'] if selected else ''),public_title=('Anas Abusultan | Master’s Sponsorship ' if lang=='en' else 'أنس أبو سلطان | دعم دراسة الماجستير ')+snapshot.get('year',''),alternate_url=reverse(('academic_preview_ar' if lang=='en' else 'academic_preview') if preview else ('academic_support_ar' if lang=='en' else 'academic_support')))
    context['applications']=applications
    context['evidence_statistics']=[item for item in groups['evidence'] if not item['asset_url']]
    context['evidence_documents']=[item for item in groups['evidence'] if item['asset_url']]
    if lang=='ar':
        for key,label in {'name':'الاسم','email':'البريد الإلكتروني','phone':'الهاتف (اختياري)','project':'الجهة / البرنامج (اختياري)','subject':'الموضوع','message':'الرسالة'}.items():
            context['contact_form'].fields[key].label=label
            context['contact_form'].fields[key].widget.attrs['placeholder']=label
    response=render(request,'academic/public.html',context)
    if preview:response['X-Robots-Tag']='noindex, nofollow'
    return response


@never_cache
def public_asset(request,asset_id):
    asset=get_object_or_404(AcademicAsset,pk=asset_id)
    page=asset.page
    owner=request.user.is_authenticated and request.user.pk==page.owner_id
    from .academic import referenced_asset_ids
    referenced=page.published and asset.pk in referenced_asset_ids(page.snapshot)
    if not owner and (not asset.approved or not referenced):raise Http404
    file=asset.thumbnail if request.GET.get('variant')=='thumbnail' and asset.thumbnail else asset.file
    if request.GET.get('variant')=='thumbnail' and is_pdf(asset) and not asset.thumbnail:raise Http404
    mime='image/webp' if file==asset.thumbnail else asset.content_type or 'application/octet-stream'
    if mime=='application/octet-stream' and is_pdf(asset):mime='application/pdf'
    if mime=='application/octet-stream' and asset.kind in ('image','portrait'):
        from PIL import Image,UnidentifiedImageError
        try:
            with file.storage.open(file.name,'rb') as stream:
                with Image.open(stream) as decoded:mime={'PNG':'image/png','JPEG':'image/jpeg','WEBP':'image/webp','GIF':'image/gif'}.get(decoded.format,'application/octet-stream')
        except (OSError,UnidentifiedImageError):raise Http404
    filename='academic-public-copy.pdf' if asset.kind not in ('image','portrait') else 'academic-image.'+{'image/png':'png','image/jpeg':'jpg','image/webp':'webp','image/gif':'gif'}.get(mime,'bin')
    if file==asset.thumbnail:filename='academic-preview.webp'
    try:response=FileResponse(file.storage.open(file.name,'rb'),as_attachment=not (mime.startswith('image/') or (mime=='application/pdf' and request.GET.get('view')=='1')),filename=filename,content_type=mime)
    except (OSError,FileNotFoundError):raise Http404
    if mime=='application/pdf' and request.GET.get('view')=='1':
        response['Content-Security-Policy']="sandbox; default-src 'none'"
        response['Referrer-Policy']='no-referrer'
    response['X-Content-Type-Options']='nosniff';response['X-Robots-Tag']='noindex'
    return response


@login_required
@never_cache
def copy_edit(request):
    from .academic_forms import AcademicCopyForm,COPY_KEYS
    page=setup_page(owner_personal(request).user)
    language='ar' if request.GET.get('lang')=='ar' else 'en'
    form=AcademicCopyForm(request.POST if request.method=='POST' else None,page=page,language=language)
    if request.method=='POST' and form.is_valid():
        with transaction.atomic():
            page=AcademicPage.objects.select_for_update().get(pk=page.pk)
            page.editorial={**page.editorial,language:{**page.editorial.get(language,{}),**{key:form.cleaned_data[key] for key in COPY_KEYS}}}
            touch(page)
        return editor_done(request,reverse('academic_dashboard')+'?section=content')
    context=dashboard_context(request,page,'content')
    context.update(form=form,language=language,save_form_id='admin-editor')
    return editor_render(request,'academic/copy.html',context)


@login_required
@never_cache
def gallery_edit(request,entry_id):
    personal=owner_personal(request)
    entry=get_object_or_404(AcademicEntry,pk=entry_id,page__owner=personal.user,kind__in=['chapter','work'])
    if request.method!='POST' or 'title_en' in request.POST:return entry_edit(request,entry.kind,entry.pk)
    formset=gallery_formset(entry,request.POST,request.FILES)
    written=[]
    if formset.is_valid():
        try:
            with transaction.atomic():
                page=AcademicPage.objects.select_for_update().get(pk=entry.page_id)
                save_gallery(formset,entry,request.user,written);touch(page)
            return editor_done(request,reverse('academic_gallery',args=[entry.pk]))
        except PermissionDenied:
            cleanup_uploads(written);raise
        except Exception as exc:
            cleanup_uploads(written);reset_failed_gallery(formset)
            formset._non_form_errors=formset.error_class(exc.messages if isinstance(exc,ValidationError) else ['Images could not be saved. Re-select new files and retry.'])
    context=dashboard_context(request,entry.page,section_for(entry))
    context.update(formset=formset,entry=entry,form=AcademicEntryForm(instance=entry,page=entry.page,kind=entry.kind),defaults=inherited(entry),save_form_id='admin-editor')
    return editor_render(request,'academic/entry.html',context)


@login_required
@never_cache
def asset_delete(request,asset_id):
    owner_personal(request)
    asset=get_object_or_404(AcademicAsset,pk=asset_id,page__owner=request.user)
    if request.method!='POST':raise Http404
    from .academic import referenced_asset_ids
    with transaction.atomic():
        page=AcademicPage.objects.select_for_update().get(pk=asset.page_id)
        if asset.entries_using.exists() or asset.university_offers.exists() or asset.document_covers.exists() or asset.academicimage_set.exists() or asset.pk in referenced_asset_ids(page.snapshot):
            messages.error(request,'This copy is still referenced. Remove its draft links and publish the revised page before deleting it. Revoke approval to withdraw it immediately.')
        else:
            asset.delete();touch(page)
            messages.success(request,'Unused copy deleted.')
    return redirect(reverse('academic_dashboard')+'?section=media')


def academic_contact(request):
    from django.core.mail import send_mail
    from smtplib import SMTPException
    if request.method!='POST':return redirect('academic_support')
    language='ar' if request.POST.get('language')=='ar' else 'en'
    page=get_object_or_404(AcademicPage,published=True,owner=public_personal().user)
    form=ContactForm(request.POST)
    if form.is_valid():
        data=form.cleaned_data
        offers=[e for e in page.snapshot.get('entries',[]) if e['kind']=='offer' and e.get('status') in ADMISSIONS]
        offer=next((e for e in offers if str(e['id'])==request.POST.get('programme')),None)
        programme=offer.get('subtitle_en','') if offer else ''
        recipient=page.snapshot.get('profile',{}).get('email') or page.owner.personal.email
        try:
            from django.conf import settings
            from django.core.mail import EmailMessage
            EmailMessage('Academic enquiry — '+data['subject'],f"Programme: {programme}\nFrom: {data['name']} ({data['email']})\nPhone: {data['phone']}\nOrganization: {data['project']}\n\n{data['message']}",settings.DEFAULT_FROM_EMAIL,[recipient],reply_to=[data['email']]).send(fail_silently=False)
        except (SMTPException,OSError):form.add_error(None,'Unable to send. Please retry or use the email link.')
        else:return redirect(reverse('academic_support_ar' if language=='ar' else 'academic_support')+'?sent=1#contact')
    return public_page(request,lang=language,contact_form_override=form)


@login_required
@never_cache
def asset_approve(request,asset_id):
    owner_personal(request)
    if not request.user.has_perm('port_app.publish_public_evidence'):raise PermissionDenied
    asset=get_object_or_404(AcademicAsset,pk=asset_id,page__owner=request.user)
    if request.method!='POST' or request.POST.get('reviewed')!='yes':raise Http404
    with transaction.atomic():
        page=AcademicPage.objects.select_for_update().get(pk=asset.page_id)
        asset.approved=True;asset.save(update_fields=['approved']);touch(page)
    return redirect(reverse('academic_dashboard')+'?section=media')


@login_required
@never_cache
def offer_delete(request,entry_id):
    personal=owner_personal(request)
    offer=get_object_or_404(AcademicEntry,pk=entry_id,page__owner=personal.user,kind='offer')
    if request.method not in ('GET','POST'):
        from django.http import HttpResponseNotAllowed
        return HttpResponseNotAllowed(['GET','POST'])
    if request.method=='POST' and request.POST.get('confirm')==str(offer.pk):
        with transaction.atomic():
            page=AcademicPage.objects.select_for_update().get(pk=offer.page_id)
            from .academic import withdraw_offer_snapshot
            withdraw_offer_snapshot(page,offer.pk)
            offer.delete()  # Self-FK programme is SET_NULL; asset FKs point outward, no document deletion.
            touch(page)
        messages.success(request,'Offer deleted. Linked costs and awards were kept unassigned; documents were retained.')
        return redirect('academic_dashboard')
    context=dashboard_context(request,offer.page,section_for(offer))
    context.update(offer=offer,funding_lines=offer.funding_items.all(),hide_actionbar=True)
    return editor_render(request,'academic/offer_delete.html',context)


@login_required
@never_cache
def reorder(request):
    from django.http import HttpResponseNotAllowed
    from .academic_dashboard import KIND_SECTIONS
    if request.method!='POST':return HttpResponseNotAllowed(['POST'])
    personal=owner_personal(request)
    kind=request.POST.get('kind')
    if kind not in dict(AcademicEntry.KINDS):return JsonResponse({'error':'Choose a valid content group.'},status=400)
    try:
        with transaction.atomic():
            page=AcademicPage.objects.select_for_update().get(owner=personal.user)
            revision=AcademicEntryForm(instance=AcademicEntry(page=page,kind=kind),page=page,kind=kind).fields['revision'].clean(request.POST.get('revision'))
            check_revision(page,revision)
            scope=page.entries.filter(kind=kind)
            if kind=='offer':
                scope=scope.filter(hidden=request.POST.get('archived')=='1')
                scope=scope.filter(status='application') if request.POST.get('group')=='applications' else scope.filter(status__in=ADMISSIONS)
            items=list(scope)
            if request.POST.get('entry_id'):
                current=int(request.POST['entry_id']);direction=request.POST.get('direction')
                if direction not in ('earlier','later'):raise ValueError
                ids=[item.pk for item in items];index=ids.index(current);other=index+(-1 if direction=='earlier' else 1)
                if 0<=other<len(ids):ids[index],ids[other]=ids[other],ids[index]
            else:ids=[int(value) for value in request.POST.getlist('order')]
            if len(ids)!=len(items) or set(ids)!={item.pk for item in items}:raise ValueError
            positions=sorted(item.position for item in items)
            if len(set(positions))!=len(positions):positions=list(range(len(items)))
            by_id={item.pk:item for item in items}
            for position,pk in zip(positions,ids):by_id[pk].position=position
            if items:AcademicEntry.objects.bulk_update(items,['position'])
            touch(page)
    except (ValueError,ValidationError) as exc:
        return JsonResponse({'error':' '.join(exc.messages) if isinstance(exc,ValidationError) else 'The content list changed or contains invalid IDs. Reload before retrying.'},status=400)
    if request.headers.get('X-Requested-With')=='XMLHttpRequest':return JsonResponse({'ok':True,'revision':page.revision,'positions':{str(item.pk):item.position for item in items}})
    section='applications' if kind=='offer' and request.POST.get('group')=='applications' else KIND_SECTIONS[kind]
    return redirect(reverse('academic_dashboard')+'?section='+section)
