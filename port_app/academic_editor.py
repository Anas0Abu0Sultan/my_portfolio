"""Draft-only editing helpers. File writes use unique private storage keys."""
from uuid import uuid4

from django.core.exceptions import PermissionDenied, ValidationError
from django.utils import timezone

from .academic_storage import evidence_key
from .media import schedule_academic_cleanup
from . import media
from .models import AcademicAsset, AcademicImage


def admin_metadata(page):
    return dict(page.editorial.get('_dashboard', {}))


def submitted(page, token):
    return bool(token and str(token) in admin_metadata(page).get('submissions', []))


def touch(page, token=None):
    metadata=admin_metadata(page)
    metadata['saved_at']=timezone.now().isoformat()
    if token:metadata['submissions']=(metadata.get('submissions', [])+[str(token)])[-30:]
    page.editorial={**page.editorial, '_dashboard':metadata}
    page.revision+=1
    page.save(update_fields=['editorial','revision'])


def check_revision(page, value):
    if value is not None and value!=page.revision:
        raise ValidationError('Another editor saved changes. Reload before retrying; your submitted text is shown below.')


def cleanup_uploads(written):
    for name,field in written:schedule_academic_cleanup(name,field)


def store_copy(page, *, label, kind, content, alt_en, alt_ar, content_type, written, approved=True):
    asset=AcademicAsset(page=page,label=label,kind=kind,approved=approved,alt_en=alt_en,alt_ar=alt_ar,content_type=content_type)
    key=evidence_key(asset,getattr(content,'name','image.png'))
    storage=asset._meta.get_field('file').storage
    written.append((key,'academic_file'))
    name=storage.save(key,content)
    if name!=key:written.append((name,'academic_file'))
    asset.file=name
    if kind in ('image','portrait'):
        derivative=media.thumbnail(asset.file)
        key=evidence_key(asset,'thumbnail.webp')
        written.append((key,'academic_thumbnail'))
        name=asset._meta.get_field('thumbnail').storage.save(key,derivative)
        if name!=key:written.append((name,'academic_thumbnail'))
        asset.thumbnail=name
    asset.save()
    return asset


def clone_copy(asset, written, **overrides):
    values=dict(label=asset.label,kind=asset.kind,alt_en=asset.alt_en,alt_ar=asset.alt_ar,content_type=asset.content_type,approved=asset.approved)
    values.update(overrides)
    with asset.file.storage.open(asset.file.name,'rb') as content:
        return store_copy(asset.page,content=content,written=written,**values)


def gallery_formset(entry, data=None, files=None):
    from .academic_forms import AcademicImageFormSet
    initial=[]
    images=list(entry.gallery.all()) if entry.pk else []
    if entry.asset_id and entry.asset.kind=='image' and not any(image.asset_id==entry.asset_id for image in images):
        initial=[dict(asset=entry.asset_id,alt_en=entry.asset.alt_en,alt_ar=entry.asset.alt_ar,position=0,legacy=True)]
    return AcademicImageFormSet(data,files,instance=entry,prefix='gallery',initial=initial)


def save_gallery(formset, entry, user, written):
    before=list(entry.gallery.values_list('pk','asset_id'))
    ids=[form.cleaned_data['id'].pk for form in formset.forms if form.cleaned_data.get('id')]
    if set(ids)!={pk for pk,_ in before} or len(ids)!=len(before):
        raise ValidationError('Gallery changed or image IDs were omitted. Reload before saving.')
    clear_legacy=bool(entry.asset_id and any(asset_id==entry.asset_id for _,asset_id in before))
    source_ids={form.cleaned_data['asset'].pk for form in formset.forms if form.cleaned_data.get('asset')}
    sources=AcademicAsset.objects.filter(page_id=entry.page_id,kind='image',pk__in=source_ids).in_bulk()
    original_assets=dict(before)
    active=[]
    for form in formset.forms:
        data=form.cleaned_data
        if not data or (not form.instance.pk and not form.has_changed()):continue
        if data.get('legacy') and data.get('asset') and data['asset'].pk==entry.asset_id:clear_legacy=True
        if data.get('DELETE'):continue
        chosen=data.get('asset');source=sources.get(chosen.pk) if chosen else None;upload=data.get('replacement')
        if chosen and not source:raise ValidationError('A selected library copy changed. Reload before saving.')
        if source and not source.approved and original_assets.get(data['id'].pk if data.get('id') else None)!=source.pk:
            raise ValidationError('Approval was revoked for a selected image. Choose a reviewed copy.')
        if upload:
            if not user.has_perm('port_app.publish_public_evidence'):raise PermissionDenied
            source=store_copy(entry.page,label=upload.name[:200],kind='image',content=upload,alt_en=data['alt_en'],alt_ar=data['alt_ar'],content_type=form.upload_content_type,written=written)
        elif source and (data.get('alt_en',source.alt_en)!=source.alt_en or data.get('alt_ar',source.alt_ar)!=source.alt_ar):
            source=clone_copy(source,written,alt_en=data['alt_en'],alt_ar=data['alt_ar'])
        form.instance.entry=entry
        form.instance.asset=source
        active.append(form)
    formset.save()
    active.sort(key=lambda form:(not bool(form.cleaned_data.get('cover')),form.cleaned_data['position']))
    for position,form in enumerate(active):form.instance.position=position
    if active:AcademicImage.objects.bulk_update([form.instance for form in active],['position'])
    if clear_legacy:
        entry.asset=None
        entry.save(update_fields=['asset'])


def reset_failed_gallery(formset):
    if formset is None:return
    for form in formset.forms:
        if hasattr(form,'cleaned_data'):
            form.instance.asset=form.cleaned_data.get('asset')
            if not form.cleaned_data.get('id'):form.instance.pk=None
