"""Owner-only dashboard presentation; never changes existing editorial records."""
import logging
from collections import Counter, defaultdict

from django.core.cache import cache
from django.core.paginator import Paginator
from django.urls import reverse
from django.utils.dateparse import parse_datetime

from .academic import inherited, funding_for, referenced_asset_ids
from .academic_editor import admin_metadata
from .academic_forms import AcademicPageForm

logger=logging.getLogger(__name__)
ADMISSIONS=('conditional','unconditional')
SECTIONS=(
    ('overview','Overview','overview','A clear view of your saved draft and published page.'),
    ('personal','Personal Information','person','Shared portfolio information and your academic introduction.'),
    ('story','My Story','story','Manage chapters, translations and their reviewed images.'),
    ('offers','University Offers','university','Conditional and unconditional admissions only.'),
    ('applications','Pending Applications','clock','Applications awaiting an admission decision.'),
    ('funding','Funding & Expenses','funding','Programme-specific costs and awards. No combined university budgets.'),
    ('achievements','Academic Achievements','achievement','Academic evidence and its reviewed supporting documents.'),
    ('experience','Experience & Projects','work','Curated portfolio records with optional academic overrides.'),
    ('documents','Documents','document','Reviewed public copies, kept in protected storage.'),
    ('media','Media Library','image','Find images, check their usage and manage reviewed copies.'),
    ('goals','Future Goals','goal','Clearly labelled aspirations and proposed future work.'),
    ('contact','Contact & Communication','contact','Contact actions and optional accountability commitments.'),
    ('content','Page Content & Translations','language','Edit page labels and editorial copy in both languages.'),
    ('settings','Settings & Publishing','settings','Publication controls and the optional portfolio cross-link.'),
)
KIND_SECTIONS={'chapter':'story','offer':'offers','cost':'funding','award':'funding','evidence':'achievements','work':'experience','project':'experience','goal':'goals','contact':'contact','commitment':'contact'}


def entry_title(entry):
    return entry.title_en or inherited(entry).get('title_en') or entry.title_ar or 'Untitled '+entry.get_kind_display().lower()


def section_for(entry):
    return 'applications' if entry.kind=='offer' and entry.status=='application' else KIND_SECTIONS[entry.kind]


def asset_size(asset):
    key='academic-asset-size:'+str(asset.transfer_key)
    result=cache.get(key)
    if result is None:
        try:size=asset.file.size if asset.file else None
        except Exception:
            logger.warning('Academic copy size unavailable for asset %s',asset.pk)
            size=None
        result={'size':size};cache.set(key,result,300)
    return result['size']


def dashboard_context(request,page,section=None):
    section=section or request.GET.get('section','overview')
    if section not in {item[0] for item in SECTIONS}:section='overview'
    entries=list(page.entries.select_related('project','experience','education','asset','logo','document_cover','programme').prefetch_related('gallery__asset'))
    assets=list(page.assets.order_by('-pk'))
    usage=defaultdict(list)
    for entry in entries:
        entry.display_title=entry_title(entry)
        entry.display_body=entry.body_en or inherited(entry).get('body_en','') or entry.body_ar
        entry.edit_url=reverse('academic_entry_edit',args=[entry.kind,entry.pk])
        gallery=list(entry.gallery.all())
        entry.image_count=len(gallery)+(1 if entry.asset_id and entry.asset.kind=='image' and not any(image.asset_id==entry.asset_id for image in gallery) else 0)
        image=gallery[0].asset if gallery else entry.asset if entry.asset_id and entry.asset.kind in ('image','portrait') else None
        entry.thumbnail_url=reverse('academic_asset',args=[image.pk])+'?variant=thumbnail' if image else ''
        entry.gallery_url=reverse('academic_gallery',args=[entry.pk]) if entry.kind in ('chapter','work') else ''
        for asset_id in {entry.asset_id,entry.logo_id,entry.document_cover_id}|{image.asset_id for image in gallery}:
            if asset_id:usage[asset_id].append({'title':entry.display_title,'url':entry.edit_url})
    active=[entry for entry in entries if not entry.hidden]
    offers=[entry for entry in active if entry.kind=='offer' and entry.status in ADMISSIONS]
    applications=[entry for entry in active if entry.kind=='offer' and entry.status=='application']
    statuses=Counter(entry.status for entry in offers)
    counts=dict(offers=len(offers),conditional=statuses['conditional'],unconditional=statuses['unconditional'],applications=len(applications),chapters=sum(entry.kind=='chapter' for entry in active),images=sum(asset.kind in ('image','portrait') for asset in assets),documents=sum(asset.kind not in ('image','portrait') for asset in assets))
    metadata=admin_metadata(page)
    published_ids=referenced_asset_ids(page.snapshot)
    categories=metadata.get('asset_categories',{})
    category_labels={'degree':'Degree certificate','transcript':'Academic transcript','ranking':'Top 10% / distinction','research':'Research document','supporting':'Supporting document'}
    for asset in assets:
        asset.usage=usage[asset.pk]
        asset.in_snapshot=asset.pk in published_ids
        asset.in_use=bool(asset.usage or asset.in_snapshot)
        asset.is_image=asset.kind in ('image','portrait')
        asset.preview_url=reverse('academic_asset',args=[asset.pk])
        asset.category=category_labels.get(categories.get(str(asset.pk)),asset.get_kind_display())
    filtered=assets
    if section=='documents':filtered=[asset for asset in filtered if not asset.is_image]
    query=request.GET.get('q','').strip().casefold()
    if query:filtered=[asset for asset in filtered if query in ' '.join((asset.label,asset.alt_en,asset.alt_ar)).casefold()]
    if request.GET.get('type'):filtered=[asset for asset in filtered if asset.kind==request.GET['type']]
    if request.GET.get('approval') in ('yes','no'):filtered=[asset for asset in filtered if asset.approved==(request.GET['approval']=='yes')]
    if request.GET.get('usage') in ('used','unused'):filtered=[asset for asset in filtered if asset.in_use==(request.GET['usage']=='used')]
    asset_page=Paginator(filtered,24).get_page(request.GET.get('p'))
    if section in ('media','documents'):
        for asset in asset_page:asset.display_size=asset_size(asset)
    budgets=[]
    for offer in offers:
        lines=[entry for entry in active if entry.programme_id==offer.pk and entry.kind in ('cost','award')]
        records=[dict(id=line.pk,kind=line.kind,programme=line.programme_id,amount=str(line.amount) if line.amount is not None else None,currency=line.currency,category=line.category,status=line.status,period=line.period,source=line.source,checked_on=line.checked_on,title=line.display_title) for line in lines]
        budget=funding_for(dict(id=offer.pk,budget_complete=offer.budget_complete,status=offer.status),records)
        budgets.append({'offer':offer,'budget':budget})
        offer.funding_status='Confirmed award recorded' if any(line.kind=='award' and line.status=='confirmed' for line in lines) else 'Funding not confirmed'
    archived=request.GET.get('archived')=='1'
    selected=[]
    kinds={'story':('chapter',),'achievements':('evidence',),'experience':('work','project'),'goals':('goal',),'contact':('contact','commitment')}
    if section in kinds:selected=[entry for entry in entries if entry.kind in kinds[section]]
    if section in ('offers','applications'):
        selected=[entry for entry in entries if entry.kind=='offer' and entry.hidden==archived and (entry.status=='application' if section=='applications' else entry.status in ADMISSIONS)]
    status_review=[entry for entry in entries if entry.kind=='offer' and entry.status not in (*ADMISSIONS,'application')]
    funding_sections=[]
    for key,label in [('tuition','Tuition Fees'),('living','Living Expenses'),('accommodation','Accommodation'),('travel','Travel'),('other','Visa and Other Expenses'),('awards','Scholarships & Funding Applications')]:
        items=[]
        for entry in entries:
            if entry.kind not in ('cost','award'):continue
            group='awards' if entry.kind=='award' else 'other' if entry.category in ('visa','other','') else entry.category
            if group=='living' and any(word in entry.display_title.casefold() for word in ('accommodation','housing','rent','سكن','إقامة')):group='accommodation'
            if group==key:items.append(entry)
        funding_sections.append({'key':key,'title':label,'entries':items})
    public=reverse('academic_landing')
    current=next(item for item in SECTIONS if item[0]==section)
    return dict(page=page,personal_info=page.owner.personal,section=section,section_title=current[1],section_description=current[3],sections=SECTIONS,entries=entries,selected_entries=selected,status_review=status_review,counts=counts,offers=offers,applications=applications,assets=assets,asset_page=asset_page,archived=archived,budgets=budgets,funding_sections=funding_sections,last_saved=parse_datetime(metadata['saved_at']) if metadata.get('saved_at') else None,publication_form=AcademicPageForm(instance=page,initial={'revision':page.revision},auto_id='publish_id_%s'),can_approve=request.user.has_perm('port_app.publish_public_evidence'),full_url=request.build_absolute_uri(public),offers_url=request.build_absolute_uri(public)+'#offers',public_url=public)
