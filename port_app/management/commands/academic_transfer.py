"""Academic-only JSON transfer. No shared records, accounts or publication state are imported."""
import base64
import hashlib
import json
import os
from decimal import Decimal
from datetime import date
from pathlib import Path
from uuid import UUID
from django.core.management.base import BaseCommand, CommandError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.forms.models import model_to_dict
from port_app.models import Personal, AcademicPage, AcademicEntry, AcademicAsset, AcademicImage, Project, Experience, Education
from port_app.academic_forms import AcademicAssetForm, AcademicEntryForm
from port_app.media import thumbnail, schedule_academic_cleanup

PAGE_FIELDS=('year','lead_en','lead_ar','request_en','request_ar','description_en','description_ar','editorial')
ENTRY_FIELDS=('key','kind','position','hidden','title_en','title_ar','subtitle_en','subtitle_ar','body_en','body_ar','status','amount','currency','period','category','source','checked_on','budget_complete','country_en','country_ar','intake')
ASSET_FIELDS=('label','kind','alt_en','alt_ar')

def scalar(value):
    return str(value) if isinstance(value,(Decimal,date,UUID)) else value

def asset_wire(asset):
    with asset.file.storage.open(asset.file.name,'rb') as f:payload=f.read()
    return dict(key=str(asset.transfer_key),**{key:getattr(asset,key) for key in ASSET_FIELDS},sha256=hashlib.sha256(payload).hexdigest(),data=base64.b64encode(payload).decode())

def entry_wire(entry):
    data={key:scalar(getattr(entry,key)) for key in ENTRY_FIELDS}
    data['programme']=entry.programme.key if entry.programme_id else None
    for field in ('asset','logo','document_cover'):
        obj=getattr(entry,field);data[field]=str(obj.transfer_key) if obj else None
    data['project']=entry.project.title if entry.project_id else None
    data['experience']={'title':entry.experience.title,'company_name':entry.experience.company_name} if entry.experience_id else None
    data['education']={'university':entry.education.university,'field_of_study':entry.education.field_of_study,'graduated_year':entry.education.graduated_year} if entry.education_id else None
    data['gallery']=[dict(asset=str(im.asset.transfer_key),position=im.position,caption_en=im.caption_en,caption_ar=im.caption_ar) for im in entry.gallery.select_related('asset').all()]
    return data

class Command(BaseCommand):
    help='Export/import academic drafts only. Import defaults to conflict refusal and never publishes.'

    def add_arguments(self,parser):
        parser.add_argument('operation',choices=['export','import'])
        parser.add_argument('file')
        parser.add_argument('--owner',required=True,help='Existing account username; no accounts are created.')
        parser.add_argument('--dry-run',action='store_true')
        parser.add_argument('--update',action='store_true',help='Explicitly replace conflicting academic draft fields only.')

    def handle(self,*args,**options):
        personal=Personal.objects.select_related('user').filter(user__username=options['owner']).first()
        if not personal:raise CommandError('Existing profile owner not found.')
        page=AcademicPage.objects.filter(owner=personal.user).first()
        path=Path(options['file'])
        if options['operation']=='export':
            from django.conf import settings
            public_roots=[Path(settings.MEDIA_ROOT),Path(settings.STATIC_ROOT),Path(__file__).resolve().parents[2]/'static']
            if any(path.resolve().is_relative_to(root.resolve()) for root in public_roots):raise CommandError('Export location must be outside public media/static storage.')
            if not page:raise CommandError('No academic page exists for this owner.')
            if options['dry_run']:
                self.stdout.write(f'Would export {page.entries.count()} entries and {page.assets.count()} reviewed copies. No file written.');return
            payload={'format':'academic-draft-v1','page':{key:getattr(page,key) for key in PAGE_FIELDS},'assets':[asset_wire(a) for a in page.assets.all()],'entries':[entry_wire(e) for e in page.entries.all()]}
            descriptor=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            with os.fdopen(descriptor,'w',encoding='utf8') as file:json.dump(payload,file,ensure_ascii=False,indent=2)
            self.stdout.write('Academic draft exported. Keep this file private; publication state and shared records excluded.');return
        if path.stat().st_size>65*1024*1024:raise CommandError('Transfer file exceeds 65 MB.')
        try:payload=json.loads(path.read_text())
        except (ValueError,OSError) as exc:raise CommandError('Invalid transfer JSON.') from exc
        if payload.get('format')!='academic-draft-v1':raise CommandError('Unsupported transfer format.')
        entries=payload.get('entries',[]);assets=payload.get('assets',[])
        if len(entries)>250 or len(assets)>100:raise CommandError('Too many entries or assets.')
        for entry in entries:
            for field in ('country_en','country_ar','intake'):entry.setdefault(field,'')
            entry.setdefault('document_cover',None)
        keys=[e.get('key') for e in entries];asset_keys=[a.get('key') for a in assets]
        if len(set(keys))!=len(keys) or len(set(asset_keys))!=len(asset_keys):raise CommandError('Duplicate transfer keys.')
        desired={key:payload['page'][key] for key in PAGE_FIELDS}
        if not isinstance(desired['editorial'],dict) or not all(isinstance(v,dict) and all(isinstance(t,str) for t in v.values()) for v in desired['editorial'].values()):raise CommandError('Invalid editorial copy.')
        from port_app.presentation import safe_external_url
        for copy in desired['editorial'].values():
            if copy.get('publication_url') and not safe_external_url(copy['publication_url']):raise CommandError('Unsafe publication URL.')
        expected_revision=page.revision if page else None
        conflicts=[];changes=[];resolved={};asset_forms={}
        if page and any(getattr(page,k)!=v for k,v in desired.items()):conflicts.append('page copy')
        for a in assets:
            try:UUID(a['key']);data=base64.b64decode(a['data'],validate=True)
            except (ValueError,KeyError) as exc:raise CommandError('Invalid asset encoding/key.') from exc
            if len(data)>2*1024*1024 or hashlib.sha256(data).hexdigest()!=a['sha256']:raise CommandError('Asset hash or size mismatch.')
            old=AcademicAsset.objects.filter(transfer_key=a['key']).first()
            if old:
                if not page or old.page_id!=page.pk:raise CommandError('Asset key conflicts with another page.')
                if asset_wire(old)!=a:raise CommandError('Immutable asset conflict. Upload a new copy with a new key.')
                continue
            suffix={'image':'.png','portrait':'.png'}.get(a['kind'],'.pdf')
            if suffix=='.png':
                from PIL import Image
                from io import BytesIO
                try:
                    with Image.open(BytesIO(data)) as image:suffix={'PNG':'.png','JPEG':'.jpg','WEBP':'.webp','GIF':'.gif'}[image.format]
                except Exception as exc:raise CommandError('Invalid transferred image.') from exc
            form=AcademicAssetForm({**{k:a[k] for k in ASSET_FIELDS},'reviewed':True},{'file':SimpleUploadedFile('reviewed-copy'+suffix,data)})
            if not form.is_valid():raise CommandError('Transferred copy failed validation: '+str(form.errors.as_text()))
            asset_forms[a['key']]=form
        for e in entries:
            if e.get('kind') not in dict(AcademicEntry.KINDS):raise CommandError('Unknown entry kind.')
            if e.get('programme') and e['kind'] not in ('cost','award'):raise CommandError('Only funding lines may have a programme parent.')
            if e.get('programme') and e['programme'] not in keys:raise CommandError('Missing programme reference.')
            if e.get('programme') and next(x['kind'] for x in entries if x['key']==e['programme'])!='offer':raise CommandError('Funding parent must be an offer.')
            if any(key and key not in asset_keys for key in [e.get('asset'),e.get('logo'),e.get('document_cover')]+[im.get('asset') for im in e.get('gallery',[])]):raise CommandError('Missing asset reference.')
            if len(e.get('gallery',[]))>20 or (e.get('gallery') and e['kind'] not in ('chapter','work')):raise CommandError('Invalid chapter gallery.')
            for image in e.get('gallery',[]):
                if not isinstance(image.get('position'),int) or image['position']<0 or any(not isinstance(image.get(k),str) or len(image[k])>240 for k in ('caption_en','caption_ar')):raise CommandError('Invalid gallery fields.')
                if next(a['kind'] for a in assets if a['key']==image['asset'])!='image':raise CommandError('Gallery copies must be images.')
            refs={}
            for field,model in [('project',Project),('experience',Experience),('education',Education)]:
                reference=e.get(field)
                if reference:
                    lookup={'title':reference} if field=='project' else reference
                    qs=model.objects.filter(user=personal.user,**lookup)
                    if qs.count()!=1:raise CommandError('Missing or ambiguous shared '+field+' reference. Existing shared records will not be created or changed.')
                    refs[field]=qs.get()
            resolved[e['key']]=refs
            old=page.entries.filter(key=e['key']).first() if page else None
            if old and entry_wire(old)!=e:conflicts.append('entry '+e['key'])
            if not old or entry_wire(old)!=e:changes.append(e)
            # Structural validation without writes, including nonnegative amounts and dates.
            candidate=AcademicEntry(**{k:e[k] for k in ENTRY_FIELDS if k not in ('amount','checked_on')},amount=e['amount'],checked_on=e['checked_on'])
            try:candidate.clean_fields(exclude=['page','programme','asset','logo','project','education','experience'])
            except Exception as exc:raise CommandError('Invalid entry fields: '+e['key']) from exc
            if e.get('amount') is not None and Decimal(str(e['amount']))<0:raise CommandError('Negative funding amount.')
        if conflicts and not options['update']:raise CommandError('Conflicts: '+', '.join(conflicts)+'. Use --dry-run --update to review an intentional draft update.')
        summary=f'{len(changes)} entries, {len(asset_forms)} new copies, {len(conflicts)} draft conflicts; shared records unchanged, no publication.'
        if options['dry_run']:self.stdout.write('Dry run: '+summary);return
        new_uploads=[]
        try:
            with transaction.atomic():
                if page:
                    page=AcademicPage.objects.select_for_update().get(pk=page.pk)
                    if page.revision!=expected_revision:raise CommandError('Draft changed during import. Retry dry-run.')
                else:page=AcademicPage(owner=personal.user)
                for k,v in desired.items():setattr(page,k,v)
                page.full_clean(exclude=['snapshot']);page.save()
                asset_map={str(a.transfer_key):a for a in page.assets.all()}
                for key,form in asset_forms.items():
                    asset=form.save(commit=False);asset.page=page;asset.transfer_key=key;asset.approved=False
                    new_uploads.append(asset);asset.save()
                    if asset.kind in ('image','portrait'):
                        asset.thumbnail.save('thumbnail.webp',thumbnail(asset.file),save=False);asset.save(update_fields=['thumbnail'])
                    asset_map[key]=asset
                mapping={e.key:e for e in page.entries.all()}
                for e in changes:
                    obj=mapping.get(e['key']) or AcademicEntry(page=page,key=e['key'])
                    for k in ENTRY_FIELDS:setattr(obj,k,e[k])
                    for k in ('project','experience','education'):setattr(obj,k,resolved[e['key']].get(k))
                    for k in ('asset','logo','document_cover'):setattr(obj,k,asset_map.get(e.get(k)))
                    obj.programme=None;obj.save();mapping[e['key']]=obj
                for e in changes:
                    obj=mapping[e['key']];obj.programme=mapping.get(e.get('programme'));obj.save(update_fields=['programme'])
                    obj.gallery.all().delete()
                    for image in e.get('gallery',[]):AcademicImage.objects.create(entry=obj,asset=asset_map[image['asset']],position=image['position'],caption_en=image['caption_en'],caption_ar=image['caption_ar'])
                if changes or asset_forms or conflicts:page.revision+=1;page.save(update_fields=['revision'])
        except Exception:
            for asset in new_uploads:
                schedule_academic_cleanup(asset.file.name);schedule_academic_cleanup(asset.thumbnail.name,'academic_thumbnail')
            raise
        self.stdout.write('Imported draft: '+summary+' New file approvals are withheld pending manual review.')
