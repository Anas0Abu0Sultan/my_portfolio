"""Draft assembly and explicit publication. No public rendering reads draft entries."""
from decimal import Decimal
from django.db import transaction
from django.forms.models import model_to_dict
from django.utils import timezone
from .models import AcademicPage, AcademicEntry, AcademicAsset, Project, Experience, Education
from .academic_defaults import LEAD_EN, LEAD_AR, CHAPTERS, OFFERS
from .presentation import profile_evidence, safe_external_url


def setup_page(owner):
    with transaction.atomic():
        page, created = AcademicPage.objects.get_or_create(owner=owner, defaults={'lead_en':LEAD_EN,'lead_ar':LEAD_AR})
        if not created:
            return page
        for i,(en,ar,body_en,body_ar) in enumerate(CHAPTERS):
            AcademicEntry.objects.create(page=page,key=f'chapter-{i}',kind='chapter',position=i,title_en=en,title_ar=ar,body_en=body_en,body_ar=body_ar)
        for i,(en,ar,programme_en,programme_ar,status) in enumerate(OFFERS):
            AcademicEntry.objects.create(page=page,key=f'offer-{i}',kind='offer',position=i,title_en=en,title_ar=ar,subtitle_en=programme_en,subtitle_ar=programme_ar,status=status)
        evidence = [
            ('degree','BSc Computer Systems Engineering · 2025','بكالوريوس هندسة أنظمة الحاسوب · 2025','Al-Azhar University – Gaza','جامعة الأزهر – غزة'),
            ('average','89.16%','89.16%','Academic average','المعدل الأكاديمي'),
            ('honours','Second Class Honours','مرتبة الشرف الثانية','Academic distinction','التقدير الأكاديمي'),
            ('ranking','Top 10%','ضمن أعلى 10%','Faculty of Engineering and IT','كلية الهندسة وتكنولوجيا المعلومات'),
            ('english','Duolingo English Test · 100','اختبار دولينغو للغة الإنجليزية · 100','CEFR B2','المستوى B2 وفق الإطار الأوروبي المرجعي للغات')]
        degree = Education.objects.filter(user=owner).order_by('-graduated_year').first()
        for i,(key,en,ar,body_en,body_ar) in enumerate(evidence):
            AcademicEntry.objects.create(page=page,key=key,kind='evidence',position=i,title_en=en,title_ar=ar,body_en=body_en,body_ar=body_ar,education=degree if key=='degree' else None,hidden=key=='english')
        # Resolve existing records; do not duplicate shared records or copy the grid.
        project = Project.objects.filter(user=owner,title__icontains='SVG').first()
        if project:
            AcademicEntry.objects.create(page=page,key='svg',kind='project',project=project,title_ar='منصة SVG للمنح الدراسية',body_en='Access to education needs clear information. My work on this scholarship platform connects my software experience with that concern. The full portfolio entry documents the implementation.',body_ar='يحتاج الوصول إلى التعليم إلى معلومات واضحة. يربط عملي على منصة المنح الدراسية بين خبرتي البرمجية واهتمامي بهذا المجال. يعرض ملف المشروع التقني تفاصيل التنفيذ.')
        for i,experience in enumerate(Experience.objects.filter(user=owner)):
            if any(term in f'{experience.title} {experience.company_name}'.lower() for term in ('techcare','flims','global communities')):
                AcademicEntry.objects.create(page=page,key=f'work-{experience.pk}',kind='work',position=i,experience=experience)
        AcademicEntry.objects.create(page=page,key='future',kind='goal',title_en='Designing for interrupted connectivity',title_ar='التصميم لاتصال متقطّع',body_en='After graduate study, I hope to explore offline data validation for field teams. A device could check missing fields and inconsistent entries locally, then synchronise a reviewable change log when connectivity returns. This is proposed future work, not a deployed product. I would like to share the methods and lessons with developers working on Palestinian health information systems.',body_ar='بعد الدراسة، أطمح إلى استكشاف التحقق من البيانات دون اتصال للفرق الميدانية. يمكن للجهاز فحص الحقول الناقصة والتناقضات محليًا، ثم مزامنة سجل تغييرات قابل للمراجعة عند عودة الاتصال. هذا عمل مستقبلي مقترح، وليس منتجًا منشورًا. وأرغب في مشاركة الأساليب والدروس مع مطوري نظم المعلومات الصحية الفلسطينية.')
        if not page.entries.filter(kind='work').exists():
            AcademicEntry.objects.create(page=page,key='techcare',kind='work',title_en='TechCare · Flims Medical',title_ar='تك كير · فليمز ميديكال',body_en='I worked on reporting and finance tools across more than ten medical laboratories, using Python, Django and PostgreSQL. My contribution connected laboratory administration with structured records and reporting.',body_ar='عملت على أدوات التقارير والإدارة المالية في أكثر من عشرة مختبرات طبية باستخدام بايثون وجانغو وبوستغري إس كيو إل. ربطت مساهمتي بين إدارة المختبرات والسجلات المنظّمة وإعداد التقارير.')
            AcademicEntry.objects.create(page=page,key='global-communities',kind='work',position=1,title_en='Global Communities · Nutrition programme with WFP',title_ar='مجتمعات عالمية · برنامج تغذية بالتعاون مع برنامج الأغذية العالمي',body_en='I supported four field teams in Gaza with data entry, quality checks, summaries and reporting for maternal and child nutrition. The work focused on the quality and usability of programme records.',body_ar='دعمت أربع فرق ميدانية في غزة بإدخال البيانات وتدقيق جودتها وإعداد الملخصات والتقارير المتعلقة بتغذية الأمهات والأطفال. ركّز العمل على جودة سجلات البرنامج وقابليتها للاستخدام.')
        if not project:
            choices=Project.objects.filter(user=owner).order_by('pk')[:2]
            for i,chosen in enumerate(choices):
                AcademicEntry.objects.create(page=page,key=f'project-{chosen.pk}',kind='project',position=i,project=chosen,title_ar=chosen.title,body_ar='يعرض ملف هذا المشروع المشكلة التي يعالجها وتفاصيل مساهمتي التقنية. يمكن الاطلاع على الشرح الكامل والتقنيات المستخدمة من خلال الرابط إلى الملف المهني.')
        for i,(en,ar) in enumerate([('Discuss funding','مناقشة التمويل'),('Introduce a scholarship contact','التعريف بجهة مانحة'),('Request verification','طلب التحقق من الوثائق')]):
            AcademicEntry.objects.create(page=page,key=f'contact-{i}',kind='contact',position=i,title_en=en,title_ar=ar)
        return page


def inherited(entry):
    if entry.project_id:
        return {'title_en':entry.project.title,'body_en':entry.project.description}
    if entry.experience_id:
        e=entry.experience
        return {'title_en':f'{e.position} · {e.company_name}','body_en':e.description}
    if entry.education_id:
        e=entry.education
        return {'title_en':f'{e.degree} {e.field_of_study} · {e.graduated_year}','body_en':e.university}
    return {}


def draft_snapshot(page, personal):
    data = {key:getattr(page,key) for key in ('year','lead_en','lead_ar','request_en','request_ar','description_en','description_ar')}
    data['editorial']={key:value for key,value in page.editorial.items() if key not in ('_dashboard','_programme_relevance')}
    data['profile']={'name':personal.name,'email':personal.email,'portrait':personal.image.name if personal.image else ''}
    data['social_links']=profile_evidence(personal).get('social_links',[])
    data['entries']=[]
    for entry in page.entries.filter(hidden=False).select_related('project','experience','education','asset'):
        item=model_to_dict(entry,exclude=['page'])
        if entry.kind=='offer':
            for language in ('en','ar'):
                item['relevance_'+language]=page.editorial.get('_programme_relevance',{}).get(f'{entry.key}:{language}','')
        defaults=inherited(entry)
        for key,value in defaults.items():
            if not item.get(key): item[key]=value
        item['amount']=str(item['amount']) if item['amount'] is not None else None
        item['checked_on']=str(item['checked_on']) if item['checked_on'] else ''
        item['asset']=entry.asset_id if entry.asset and entry.asset.approved else None
        item['gallery']=[{'asset':im.asset_id,'caption_en':im.caption_en,'caption_ar':im.caption_ar,'position':im.position,'alt_en':im.asset.alt_en,'alt_ar':im.asset.alt_ar} for im in entry.gallery.select_related('asset').all() if im.asset.approved]
        if entry.logo_id and (entry.logo.page_id!=page.pk or not entry.logo.approved):item['logo']=None
        item['source']=safe_external_url(item.get('source'))
        data['entries'].append(item)
    data['publications']=profile_evidence(personal).get('publications',[])
    return data


def publish(page, personal, user):
    from django.core.exceptions import ValidationError
    for entry in page.entries.filter(hidden=False).select_related('asset','logo'):
        for asset in (entry.asset,entry.logo,entry.document_cover):
            if asset and (asset.page_id!=page.pk or not asset.approved):raise ValidationError('Review file approval for: '+entry.key)
        from django.db.models import Q
        if entry.gallery.filter(Q(asset__approved=False)|~Q(asset__page_id=page.pk)).exists():raise ValidationError('Approve or remove unreviewed chapter images: '+(entry.title_en or entry.key))
    snapshot=draft_snapshot(page,personal)
    # New shared edits cannot silently publish: only this explicit snapshot action reads them.
    from django.core.exceptions import ValidationError
    if page.owner_id!=user.pk:raise ValidationError('Only the page owner can publish.')
    for entry in snapshot['entries']:
        if not entry.get('title_en') or not entry.get('title_ar'):
            raise ValidationError('Each visible item needs an English and Arabic title. Review: '+entry['key'])
        if entry['kind']=='offer' and (not entry.get('subtitle_en') or not entry.get('subtitle_ar') or entry.get('status') not in ('conditional','unconditional','application')):
            raise ValidationError('Complete both programme names and admission status: '+entry['key'])
    if not page.lead_en or not page.lead_ar:raise ValidationError('Add an introduction in both languages before publishing.')
    page.snapshot=snapshot
    page.published=True
    page.published_at=timezone.now()
    page.save(update_fields=['snapshot','published','published_at'])


def funding_for(offer, entries):
    """Never combine programmes/currencies. Restrict confirmed awards by expense category."""
    costs=[e for e in entries if e['kind']=='cost' and e['programme']==offer['id']]
    awards=[e for e in entries if e['kind']=='award' and e['programme']==offer['id']]
    result={'complete':False,'costs':costs,'awards':awards,'compatible_awards':[],'other_awards':awards}
    if offer.get('status')=='application':return result
    currencies={e['currency'] for e in costs+awards}
    complete=bool(offer['budget_complete'] and costs and len(currencies)==1 and '' not in currencies)
    complete=complete and all(e['amount'] is not None and Decimal(e['amount'])>=0 and e['period'] and e['source'] and e['checked_on'] for e in costs+awards)
    # Periods must explicitly agree. Never silently add monthly and annual amounts.
    periods={e.get('period','').strip().casefold() for e in costs+awards if e.get('status')=='confirmed' or e['kind']=='cost'}
    complete=complete and len(periods)==1 and '' not in periods
    complete=complete and all(e['category'] and e['status'] in ('confirmed','estimate') for e in costs)
    complete=complete and all(e['status'] in ('confirmed','estimate','application') for e in awards)
    if not complete:
        return result
    buckets={}
    for cost in costs:
        buckets[cost['category']]=buckets.get(cost['category'],Decimal(0))+Decimal(cost['amount'])
    confirmed=[a for a in awards if a['status']=='confirmed']
    for award in confirmed:
        if award['category']:
            category=award['category']; buckets[category]=max(Decimal(0),buckets.get(category,Decimal(0))-Decimal(award['amount']))
    gap=max(Decimal(0),sum(buckets.values())-sum(Decimal(a['amount']) for a in confirmed if not a['category']))
    categories={cost['category'] for cost in costs}
    compatible=[award for award in confirmed if not award['category'] or award['category'] in categories]
    return {**result,'complete':True,'gap':gap,'currency':next(iter(currencies)),
            'compatible_awards':compatible,'other_awards':[award for award in awards if award not in compatible]}


def referenced_asset_ids(snapshot):
    ids=set()
    for entry in snapshot.get('entries',[]):
        ids.update(value for value in (entry.get('asset'),entry.get('logo'),entry.get('document_cover')) if value)
        ids.update(image['asset'] for image in entry.get('gallery',[]))
    return ids


def withdraw_offer_snapshot(page,offer_id):
    """Explicit withdrawal only: never capture unrelated draft edits or delete funding rows."""
    if not page.snapshot:return
    snapshot=dict(page.snapshot)
    snapshot['entries']=[entry for entry in snapshot.get('entries',[]) if entry.get('id')!=offer_id and not (entry.get('kind') in ('cost','award') and entry.get('programme')==offer_id)]
    page.snapshot=snapshot
    page.save(update_fields=['snapshot'])
