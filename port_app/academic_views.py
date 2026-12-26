from uuid import uuid4
from urllib.parse import urlencode, quote
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import Http404, FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from .ownership import public_personal, require_owner
from .forms import ContactForm
from .media import available_file
from .models import Personal, AcademicPage, AcademicEntry, AcademicAsset
from .academic import setup_page, draft_snapshot, inherited, publish, funding_for
from .presentation import profile_evidence
from .academic_forms import AcademicPageForm, AcademicEntryForm, AcademicAssetForm


LABELS = {
'en':dict(portfolio='← Portfolio',funding='Funding',story='Story',offers='Offers',impact='Impact',contact='Contact',discuss='Discuss sponsorship',view_offers='View my offers',location='Gaza, Palestine',year='Academic year',story_link='Read my story ↓',offer_count='published university offers · admission is separate from funding',funding_title='Where funding would help',funding_copy='I’m looking for support with the costs of graduate study. Each programme has its own budget; alternative universities are never added together. An introduction to a suitable funding programme would also help.',choose='Choose a programme',show='Show programme',incomplete='I welcome support towards this programme. Please get in touch to discuss the costs and funding options.',gap='Remaining funding gap',costs='Programme costs',awards='Funding and applications',none='No published costs yet.',story_title='The work that brought me here',offers_title='An offer is a beginning.',offers_copy='Admission, funding and enrolment are separate. These offers do not imply a funded place.',details='Programme details',close='Close',verification='Request verification',letter='View redacted offer letter',evidence='Academic evidence',work='Work with a practical purpose',projects='Selected work',full_project='Read the technical case study ↗',research='Research on the portfolio ↗',experience='Full professional experience ↗',future='After the degree',future_label='Proposed future work',contact_title='Let’s discuss the next step.',contact_copy='A conversation about funding, an introduction, or a request to verify a record is welcome. There is no payment collection on this page.',copy='Copy email',print='Print sponsor summary',cv='Academic CV ↓',no_offers='University offers will appear here after review.',unconditional='Unconditional admission',conditional='Conditional admission',application='Application',estimate='Estimate',confirmed='Confirmed',budget='Budget details',checked='Checked',source='Source',caption='Software, records and the people who use them.',preview='Private draft preview · not published',accountability='Accountability'),
'ar':dict(portfolio='← الملف المهني',funding='التمويل',story='قصتي',offers='القبول الجامعي',impact='الأثر',contact='تواصل',discuss='مناقشة دعم الدراسة',view_offers='عروض القبول الجامعي',location='غزة، فلسطين',year='العام الأكاديمي',story_link='اقرأ قصتي ↓',offer_count='عروض قبول جامعي منشورة · القبول مستقل عن التمويل',funding_title='كيف يساعدني التمويل',funding_copy='أبحث عن دعم لتكاليف الدراسات العليا. لكل برنامج ميزانيته المستقلة، ولا تُجمع تكاليف الجامعات البديلة معًا. ويسعدني أيضًا التعريف ببرنامج تمويل مناسب.',choose='اختر البرنامج',show='عرض البرنامج',incomplete='أرحب بدعم دراستي في هذا البرنامج. يسعدني التواصل لمناقشة التكاليف وفرص التمويل.',gap='الفجوة التمويلية المتبقية',costs='تكاليف البرنامج',awards='التمويل والطلبات',none='لم تُنشر تكاليف بعد.',story_title='العمل الذي قادني إلى هذه الخطوة',offers_title='القبول بداية الطريق.',offers_copy='القبول والتمويل والالتحاق أمور مستقلة. لا تعني هذه العروض الحصول على مقعد مموّل.',details='تفاصيل البرنامج',close='إغلاق',verification='طلب التحقق',letter='عرض نسخة من خطاب القبول منقّحة للنشر',evidence='شواهد أكاديمية',work='خبرة مرتبطة باحتياجات عملية',projects='أعمال مختارة',full_project='قراءة تفاصيل المشروع التقنية ↗',research='البحث العلمي في الملف المهني ↗',experience='الخبرات المهنية كاملة ↗',future='بعد الماجستير',future_label='عمل مستقبلي مقترح',contact_title='لنتحدث عن الخطوة التالية.',contact_copy='أرحب بمناقشة التمويل أو التعريف بجهة مناسبة أو طلب التحقق من وثيقة. لا تُجمع أي مدفوعات من خلال هذه الصفحة.',copy='نسخ البريد الإلكتروني',print='طباعة ملخص لجهة الدعم',cv='السيرة الأكاديمية ↓',no_offers='ستظهر عروض القبول هنا بعد مراجعتها.',unconditional='قبول غير مشروط',conditional='قبول مشروط',application='طلب قيد التقديم',estimate='تقديري',confirmed='مؤكّد',budget='تفاصيل الميزانية',checked='تاريخ التحقق',source='المصدر',caption='البرمجيات والسجلات والأشخاص الذين يستخدمونها.',preview='معاينة مسودة خاصة · غير منشورة',accountability='المتابعة والمساءلة')}


def owner_personal(request):
    # This preserves the existing single-profile routing rule.
    return require_owner(request)


@login_required
@never_cache
def dashboard(request):
    personal=owner_personal(request)
    page=setup_page(request.user)
    error=''
    if request.method=='POST':
        with transaction.atomic():
            page=AcademicPage.objects.select_for_update().get(pk=page.pk)
            form=AcademicPageForm(request.POST,instance=page)
            if request.POST.get('action')=='unpublish':
                page.published=False;page.save(update_fields=['published'])
                messages.success(request,'Page unpublished. Public content and evidence are unavailable.')
                return redirect('academic_dashboard')
            if form.is_valid():
                if form.cleaned_data['revision']!=page.revision:
                    error='Another editor saved this page. Reload before saving; your submitted text remains below.'
                else:
                    page=form.save(commit=False);page.revision+=1;page.save()
                    if request.POST.get('action')=='publish':
                        try:publish(page,personal,request.user)
                        except Exception as exc:
                            from django.core.exceptions import ValidationError
                            if not isinstance(exc,ValidationError):raise
                            form.add_error(None,exc)
                            transaction.set_rollback(True)
                            return render(request,'academic/dashboard.html',dict(personal_info=personal,page=page,form=form,error='',entries=page.entries.all(),kinds=AcademicEntry.KINDS,assets=page.assets.all(),full_url=request.build_absolute_uri(reverse('academic_support')),offers_url=request.build_absolute_uri(reverse('academic_support'))+'#offers'))
                        messages.success(request,'Published the reviewed draft snapshot.')
                    else:messages.success(request,'Draft saved. The published version is unchanged.')
                    return redirect('academic_dashboard')
    else:form=AcademicPageForm(instance=page,initial={'revision':page.revision})
    full=request.build_absolute_uri(reverse('academic_support'))
    response=render(request,'academic/dashboard.html',dict(personal_info=personal,page=page,form=form,error=error,entries=page.entries.all(),kinds=AcademicEntry.KINDS,full_url=full,offers_url=full+'#offers',assets=page.assets.all(),can_approve=request.user.has_perm('port_app.publish_public_evidence')))
    response['X-Robots-Tag']='noindex, nofollow'
    return response


@login_required
@never_cache
def entry_edit(request,kind,entry_id=None):
    personal=owner_personal(request);page=setup_page(request.user)
    if kind not in dict(AcademicEntry.KINDS):raise Http404
    entry=get_object_or_404(AcademicEntry,page=page,pk=entry_id,kind=kind) if entry_id else AcademicEntry(page=page,kind=kind,key=uuid4().hex)
    form=AcademicEntryForm(request.POST if request.method=='POST' else None,instance=entry,page=page,kind=kind)
    if request.method=='POST':
        with transaction.atomic():
            locked=AcademicPage.objects.select_for_update().get(pk=page.pk)
            if request.POST.get('action') in ('hide','remove','restore','archive') and entry.pk:
                entry.hidden=request.POST['action']!='restore';entry.save(update_fields=['hidden'])
                if kind=='offer' and entry.hidden:
                    from .academic import withdraw_offer_snapshot
                    withdraw_offer_snapshot(locked,entry.pk)
            elif request.POST.get('action')=='defaults' and entry.pk:
                for name in inherited(entry):setattr(entry,name,'')
                entry.save()
            elif form.is_valid():
                form.save()
                if kind=='offer' and entry.hidden:
                    from .academic import withdraw_offer_snapshot
                    withdraw_offer_snapshot(locked,entry.pk)
            else:return render(request,'academic/entry.html',dict(form=form,entry=entry,defaults=inherited(entry)))
            locked.revision+=1;locked.save(update_fields=['revision'])
        return redirect('academic_dashboard')
    return render(request,'academic/entry.html',dict(form=form,entry=entry,defaults=inherited(entry)))


@login_required
@never_cache
def asset_edit(request):
    personal=owner_personal(request);page=setup_page(request.user)
    if not request.user.has_perm('port_app.publish_public_evidence'):raise PermissionDenied
    form=AcademicAssetForm(request.POST if request.method=='POST' else None,request.FILES or None)
    if request.method=='POST' and form.is_valid():
        asset=form.save(commit=False);asset.page=page;asset.approved=True
        try:
            with transaction.atomic():
                asset.save()
                if asset.kind in ('image','portrait'):
                    from .media import thumbnail
                    asset.thumbnail.save('thumbnail.webp',thumbnail(asset.file),save=False)
                    asset.save(update_fields=['thumbnail'])
        except Exception:
            from .media import schedule_academic_cleanup
            schedule_academic_cleanup(asset.file.name)
            schedule_academic_cleanup(asset.thumbnail.name,'academic_thumbnail')
            form.add_error(None,'Upload failed. Re-select the file and retry; no existing file was changed.')
            return render(request,'academic/asset.html',{'form':form})
        messages.success(request,'Reviewed public copy saved privately. Attach it to a draft entry, then publish to make it available.')
        return redirect('academic_dashboard')
    return render(request,'academic/asset.html',{'form':form})


@login_required
@never_cache
def asset_revoke(request,asset_id):
    owner_personal(request)
    asset=get_object_or_404(AcademicAsset,pk=asset_id,page__owner=request.user)
    if request.method!='POST':raise Http404
    asset.approved=False;asset.save(update_fields=['approved'])
    return redirect('academic_dashboard')


def localize(snapshot,lang):
    items=[]
    for raw in snapshot.get('entries',[]):
        item=dict(raw)
        for field in ('title','subtitle','body','country'):item[field]=item.get(field+'_'+lang) or item.get(field+'_en','')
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
    offers=groups['offer']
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
        gallery=[]
        for image in item.get('gallery',[]):
            copy=assets.get(image['asset'])
            if copy:
                url=reverse('academic_asset',args=[copy.pk])
                gallery.append({'url':url,'thumbnail_url':url+'?variant=thumbnail','caption':image.get('caption_'+lang,''),'alt':copy.alt_ar if lang=='ar' else copy.alt_en})
        item['gallery']=gallery
        item['asset_alt']=(asset.alt_ar if lang=='ar' else asset.alt_en) if asset else ''
    # A CV/portrait is public only when explicitly attached to a visible evidence entry.
    attached={e.get('asset') for e in entries}
    cv=next((a for a in assets.values() if a.kind=='cv' and a.pk in attached),None)
    portrait=next((a for a in assets.values() if a.kind=='portrait' and a.pk in attached),None)
    labels=dict(LABELS[lang])
    labels.update(snapshot.get('editorial',{}).get(lang,{}))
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
    highlights += [{'value':str(len(offers)),'label':labels['offers']},{'value':str(len(snapshot.get('publications',[]))),'label':'أبحاث منشورة' if lang=='ar' else 'Publications'}]
    profile=snapshot.get('profile',{})
    from types import SimpleNamespace
    public_profile=personal if preview else SimpleNamespace(name=profile.get('name',''),email=profile.get('email',''))
    saved_portrait=personal.image if preview else personal._meta.get_field('image').attr_class(personal,personal._meta.get_field('image'),profile.get('portrait',''))
    context=dict(intro=' '.join(intro_words[:intro_cut]),intro_tail=' '.join(intro_words[intro_cut:]),highlights=highlights,contact_form=contact_form_override if contact_form_override is not None else ContactForm(initial={'subject':'Master’s sponsorship '+snapshot.get('year',''),'project':selected['subtitle'] if selected else ''}),contact_success=request.GET.get('sent')=='1',portrait_image=saved_portrait if available_file(saved_portrait) else '',personal_info=public_profile,snapshot=snapshot,lang=lang,rtl=lang=='ar',labels=labels,preview=preview,groups=groups,offers=offers,selected_offer=selected,budget=budget,lead=snapshot.get('lead_'+lang),request_text=snapshot.get('request_'+lang),meta_description=snapshot.get('description_'+lang),social_links=snapshot.get('social_links',[]) if not preview else profile_evidence(personal).get('social_links',[]),academic_cv=reverse('academic_asset',args=[cv.pk]) if cv else '',academic_portrait=reverse('academic_asset',args=[portrait.pk]) if portrait else '',contact_subject='Master’s sponsorship '+snapshot.get('year','')+' — '+(selected['subtitle'] if selected else ''),public_title=('Anas Abusultan | Master’s Sponsorship ' if lang=='en' else 'أنس أبو سلطان | دعم دراسة الماجستير ')+snapshot.get('year',''),alternate_url=reverse(('academic_preview_ar' if lang=='en' else 'academic_preview') if preview else ('academic_support_ar' if lang=='en' else 'academic_support')))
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
    mime='image/webp' if file==asset.thumbnail else asset.content_type or 'application/octet-stream'
    if mime=='application/octet-stream' and asset.kind in ('image','portrait'):
        from PIL import Image,UnidentifiedImageError
        try:
            with file.storage.open(file.name,'rb') as stream:
                with Image.open(stream) as decoded:mime={'PNG':'image/png','JPEG':'image/jpeg','WEBP':'image/webp','GIF':'image/gif'}.get(decoded.format,'application/octet-stream')
        except (OSError,UnidentifiedImageError):raise Http404
    filename='academic-public-copy.pdf' if asset.kind not in ('image','portrait') else 'academic-image.'+{'image/png':'png','image/jpeg':'jpg','image/webp':'webp','image/gif':'gif'}.get(mime,'bin')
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
    from .academic_forms import AcademicCopyForm
    page=setup_page(owner_personal(request).user)
    language='ar' if request.GET.get('lang')=='ar' else 'en'
    form=AcademicCopyForm(request.POST if request.method=='POST' else None,page=page,language=language)
    if request.method=='POST' and form.is_valid():
        with transaction.atomic():
            page=AcademicPage.objects.select_for_update().get(pk=page.pk)
            page.editorial={**page.editorial,language:form.cleaned_data};page.revision+=1
            page.save(update_fields=['editorial','revision'])
        return redirect('academic_dashboard')
    return render(request,'academic/copy.html',{'form':form,'language':language})


@login_required
@never_cache
def gallery_edit(request,entry_id):
    from .models import AcademicImage
    from .academic_forms import AcademicImageFormSet
    personal=owner_personal(request)
    entry=get_object_or_404(AcademicEntry,pk=entry_id,page__owner=personal.user,kind__in=['chapter','work'])
    formset=AcademicImageFormSet(request.POST if request.method=='POST' else None,instance=entry,prefix='gallery')
    if request.method=='POST' and formset.is_valid():
        with transaction.atomic():
            page=AcademicPage.objects.select_for_update().get(pk=entry.page_id)
            formset.save()
            entry.asset=None  # Gallery now owns all chapter image references, including removal of the last image.
            entry.save(update_fields=['asset'])
            page.revision+=1;page.save(update_fields=['revision'])
        return redirect('academic_gallery',entry_id=entry.pk)
    return render(request,'academic/gallery_edit.html',{'entry':entry,'formset':formset})


@login_required
@never_cache
def asset_delete(request,asset_id):
    owner_personal(request)
    asset=get_object_or_404(AcademicAsset,pk=asset_id,page__owner=request.user)
    if request.method!='POST':raise Http404
    from .academic import referenced_asset_ids
    if asset.entries_using.exists() or asset.university_offers.exists() or asset.document_covers.exists() or asset.academicimage_set.exists() or asset.pk in referenced_asset_ids(asset.page.snapshot):
        messages.error(request,'This copy is still referenced. Remove its draft links and publish the revised page before deleting it. Revoke approval to withdraw it immediately.')
    else:
        with transaction.atomic():asset.delete()
        messages.success(request,'Unused copy deleted.')
    return redirect('academic_dashboard')


def academic_contact(request):
    from django.core.mail import send_mail
    from smtplib import SMTPException
    if request.method!='POST':return redirect('academic_support')
    language='ar' if request.POST.get('language')=='ar' else 'en'
    page=get_object_or_404(AcademicPage,published=True,owner=public_personal().user)
    form=ContactForm(request.POST)
    if form.is_valid():
        data=form.cleaned_data
        offers=[e for e in page.snapshot.get('entries',[]) if e['kind']=='offer']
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
    asset.approved=True;asset.save(update_fields=['approved'])
    return redirect('academic_dashboard')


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
            page.revision+=1;page.save(update_fields=['revision'])
        messages.success(request,'Offer deleted. Linked costs and awards were kept unassigned; documents were retained.')
        return redirect('academic_dashboard')
    return render(request,'academic/offer_delete.html',{'offer':offer,'funding_lines':offer.funding_items.all()})
