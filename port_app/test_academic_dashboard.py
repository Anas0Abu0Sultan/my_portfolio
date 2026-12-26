from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth.models import User, Permission
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from . import test_redesign as fixtures
from .academic import publish
from .models import AcademicEntry, AcademicAsset, AcademicImage, AcademicPage


class PathlessStorage(Storage):
    def __init__(self):self.files={}
    def _open(self,name,mode='rb'):return ContentFile(self.files[name],name=name)
    def _save(self,name,content):self.files[name]=content.read();return name
    def exists(self,name):return name in self.files
    def delete(self,name):self.files.pop(name,None)
    def size(self,name):return len(self.files[name])
    def path(self,name):raise NotImplementedError('Private remote storage has no path')
    def url(self,name):raise NotImplementedError('Private copies have no storage URL')


@override_settings(ALLOWED_HOSTS=['testserver'], EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class AcademicDashboardTests(TestCase):
    setUp = fixtures.RedesignTests.setUp
    approved_image = fixtures.RedesignTests.approved_image

    def page_data(self, **extra):
        self.page.refresh_from_db()
        values = {name: getattr(self.page, name) for name in ('year', 'lead_en', 'lead_ar', 'request_en', 'request_ar', 'description_en', 'description_ar')}
        return {**values, 'revision': self.page.revision, **extra}

    def entry_data(self, entry, **extra):
        self.page.refresh_from_db()
        values={name:getattr(entry,name) for name in ('title_en','title_ar','subtitle_en','subtitle_ar','body_en','body_ar','position')}
        return {**values,'revision':self.page.revision,'submission_token':str(uuid4()),**extra}

    def gallery_data(self, entry):
        images=list(entry.gallery.select_related('asset'))
        data={'gallery-TOTAL_FORMS':str(len(images)),'gallery-INITIAL_FORMS':str(len(images))}
        for index,image in enumerate(images):
            for key,value in dict(id=image.pk,entry=entry.pk,asset=image.asset_id,position=image.position,caption_en=image.caption_en,caption_ar=image.caption_ar,alt_en=image.asset.alt_en,alt_ar=image.asset.alt_ar).items():data[f'gallery-{index}-{key}']=value
        return data

    def add_upload(self,data,index=0):
        data.update({f'gallery-{index}-replacement':fixtures.picture('inline.png'),f'gallery-{index}-reviewed':'on',f'gallery-{index}-alt_en':'Reviewed synthetic image',f'gallery-{index}-alt_ar':'صورة تجريبية معتمدة',f'gallery-{index}-position':str(index)})
        return data

    def test_publish_validation_error_renders_after_transaction_rollback(self):
        publish(self.page, self.personal, self.owner)
        snapshot = self.page.snapshot
        with patch('port_app.academic_views.publish', side_effect=ValidationError('Review this bilingual item.')):
            response = self.client.post(reverse('academic_dashboard'), self.page_data(action='publish', lead_en='Keep this submitted edit.'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Review this bilingual item.')
        self.assertContains(response, 'Keep this submitted edit.')
        self.page.refresh_from_db()
        self.assertEqual(self.page.snapshot, snapshot)
        self.assertNotEqual(self.page.lead_en, 'Keep this submitted edit.')

    def test_public_applications_are_separate_from_offers_and_funding(self):
        application = AcademicEntry.objects.create(page=self.page, key='pending-test', kind='offer', title_en='Pending Test University', title_ar='جامعة اختبار قيد المراجعة', subtitle_en='MSc Test Programme', subtitle_ar='ماجستير تجريبي', status='application')
        publish(self.page, self.personal, self.owner)
        response = self.client.get(reverse('academic_support'), {'programme': application.pk})
        self.assertEqual(len(response.context['offers']), 3)
        self.assertEqual([item['id'] for item in response.context['applications']], [application.pk])
        self.assertNotEqual(response.context['selected_offer']['id'], application.pk)
        self.assertContains(response, 'Application under review')
        self.assertContains(response, 'Pending Test University')

    def test_every_dashboard_section_renders_with_isolated_assets(self):
        from .academic_dashboard import SECTIONS
        for key,*_ in SECTIONS:
            response=self.client.get(reverse('academic_dashboard'),{'section':key})
            self.assertEqual(response.status_code,200,key)
            self.assertContains(response,'academic-admin.css')
            self.assertNotContains(response,'href="/static/css/academic.css"')
        self.assertEqual(self.page.entries.filter(kind='chapter').count(),6)

    def test_inline_upload_saves_text_and_image_together(self):
        self.owner.user_permissions.add(Permission.objects.get(codename='publish_public_evidence'))
        chapter=self.page.entries.filter(kind='chapter').first()
        data=self.entry_data(chapter,title_en='Edited chapter',title_ar='فصل محرر',**{'gallery-TOTAL_FORMS':'1','gallery-INITIAL_FORMS':'0'})
        self.add_upload(data)
        response=self.client.post(reverse('academic_entry_edit',args=['chapter',chapter.pk]),data)
        self.assertEqual(response.status_code,302)
        chapter.refresh_from_db();self.assertEqual(chapter.title_en,'Edited chapter')
        image=chapter.gallery.get()
        self.assertTrue(image.asset.approved);self.assertTrue(image.asset.thumbnail)
        self.assertTrue(image.asset.file.name.startswith('reviewed/'))
        self.client.logout();self.assertEqual(self.client.get(reverse('academic_asset',args=[image.asset_id])).status_code,404)

    def test_replacement_retains_other_images_and_published_copy(self):
        old=self.approved_image();other=self.approved_image()
        chapter=self.page.entries.filter(kind='chapter').first()
        first=AcademicImage.objects.create(entry=chapter,asset=old,caption_en='Published caption',position=0)
        second=AcademicImage.objects.create(entry=chapter,asset=other,position=1)
        publish(self.page,self.personal,self.owner);snapshot=self.page.snapshot
        data=self.entry_data(chapter,**self.gallery_data(chapter));self.add_upload(data)
        data['gallery-0-caption_en']='Private replacement caption'
        self.assertEqual(self.client.post(reverse('academic_entry_edit',args=['chapter',chapter.pk]),data).status_code,302)
        first.refresh_from_db();second.refresh_from_db();self.page.refresh_from_db()
        self.assertNotEqual(first.asset_id,old.pk);self.assertEqual(second.asset_id,other.pk)
        self.assertEqual(first.position,0);self.assertEqual(self.page.snapshot,snapshot)
        self.assertTrue(old.file.storage.exists(old.file.name))
        self.client.logout();self.assertEqual(self.client.get(reverse('academic_asset',args=[first.asset_id])).status_code,404)
        self.assertContains(self.client.get(reverse('academic_support')),'Published caption')

    def test_removal_detaches_and_shared_published_asset_is_protected(self):
        asset=self.approved_image();chapters=list(self.page.entries.filter(kind='chapter')[:2])
        image=AcademicImage.objects.create(entry=chapters[0],asset=asset)
        AcademicImage.objects.create(entry=chapters[1],asset=asset)
        publish(self.page,self.personal,self.owner)
        data=self.entry_data(chapters[0],**self.gallery_data(chapters[0]));data['gallery-0-DELETE']='on'
        self.assertEqual(self.client.post(reverse('academic_entry_edit',args=['chapter',chapters[0].pk]),data).status_code,302)
        self.assertFalse(AcademicImage.objects.filter(pk=image.pk).exists())
        self.assertTrue(AcademicEntry.objects.filter(pk=chapters[0].pk).exists())
        self.client.post(reverse('academic_asset_delete',args=[asset.pk]))
        self.assertTrue(AcademicAsset.objects.filter(pk=asset.pk).exists());self.assertTrue(asset.file.storage.exists(asset.file.name))

    def test_gallery_order_cover_and_caption_persist(self):
        asset=self.approved_image();chapter=self.page.entries.filter(kind='chapter').first()
        images=[AcademicImage.objects.create(entry=chapter,asset=asset,position=index) for index in range(3)]
        data=self.entry_data(chapter,**self.gallery_data(chapter));data.update({'gallery-2-cover':'on','gallery-2-caption_en':'Lead caption','gallery-2-caption_ar':'وصف الصورة الرئيسية'})
        self.assertEqual(self.client.post(reverse('academic_entry_edit',args=['chapter',chapter.pk]),data).status_code,302)
        self.assertEqual(list(chapter.gallery.values_list('pk',flat=True)),[images[2].pk,images[0].pk,images[1].pk])
        images[2].refresh_from_db();self.assertEqual(images[2].caption_ar,'وصف الصورة الرئيسية')

    def test_cross_parent_image_and_foreign_asset_are_rejected(self):
        asset=self.approved_image();chapters=list(self.page.entries.filter(kind='chapter')[:2])
        image=AcademicImage.objects.create(entry=chapters[0],asset=asset)
        other=AcademicImage.objects.create(entry=chapters[1],asset=asset)
        data=self.entry_data(chapters[0],**self.gallery_data(chapters[0]));data['gallery-0-id']=other.pk
        self.assertEqual(self.client.post(reverse('academic_entry_edit',args=['chapter',chapters[0].pk]),data).status_code,200)
        self.assertTrue(AcademicImage.objects.filter(pk=image.pk,entry=chapters[0],asset=asset).exists())
        foreign_page=AcademicPage.objects.create(owner=User.objects.create_user(username='foreign-assets'))
        foreign=AcademicAsset.objects.create(page=foreign_page,label='Not yours',kind='image',approved=True,file='reviewed/foreign.png')
        data=self.entry_data(chapters[0],**self.gallery_data(chapters[0]));data['gallery-0-asset']=foreign.pk
        self.assertEqual(self.client.post(reverse('academic_entry_edit',args=['chapter',chapters[0].pk]),data).status_code,200)
        image.refresh_from_db();self.assertEqual(image.asset_id,asset.pk)

    def test_upload_permission_review_and_invalid_type_are_enforced(self):
        chapter=self.page.entries.filter(kind='chapter').first()
        def payload():return self.add_upload(self.entry_data(chapter,**{'gallery-TOTAL_FORMS':'1','gallery-INITIAL_FORMS':'0'}))
        self.assertEqual(self.client.post(reverse('academic_entry_edit',args=['chapter',chapter.pk]),payload()).status_code,403)
        self.owner.user_permissions.add(Permission.objects.get(codename='publish_public_evidence'))
        data=payload();data.pop('gallery-0-reviewed')
        response=self.client.post(reverse('academic_entry_edit',args=['chapter',chapter.pk]),data)
        self.assertEqual(response.status_code,200);self.assertContains(response,'This field is required.')
        data=payload();data['gallery-0-replacement']=fixtures.picture('not-an-image.html')
        self.assertContains(self.client.post(reverse('academic_entry_edit',args=['chapter',chapter.pk]),data),'extension must match')
        self.assertFalse(chapter.gallery.exists());self.assertFalse(self.page.assets.exists())

    def test_failed_inline_upload_rolls_back_and_cleans_only_new_files(self):
        old=self.approved_image();chapter=self.page.entries.filter(kind='chapter').first()
        image=AcademicImage.objects.create(entry=chapter,asset=old)
        before={path for path in self.root.rglob('*') if path.is_file()}
        data=self.entry_data(chapter,title_en='Keep this user edit',**self.gallery_data(chapter));self.add_upload(data)
        with patch('port_app.media.thumbnail',side_effect=OSError('Test storage failure')):
            with self.captureOnCommitCallbacks(execute=True):response=self.client.post(reverse('academic_entry_edit',args=['chapter',chapter.pk]),data)
        self.assertContains(response,'Keep this user edit');self.assertContains(response,'Re-select new files')
        image.refresh_from_db();self.assertEqual(image.asset_id,old.pk)
        self.assertEqual({path for path in self.root.rglob('*') if path.is_file()},before)

    def test_duplicate_new_entry_submission_creates_one_image_only(self):
        self.owner.user_permissions.add(Permission.objects.get(codename='publish_public_evidence'))
        token=str(uuid4());chapter=AcademicEntry(page=self.page,kind='chapter',title_en='One new chapter',title_ar='فصل جديد واحد')
        for _ in range(2):
            data=self.entry_data(chapter,submission_token=token,**{'gallery-TOTAL_FORMS':'1','gallery-INITIAL_FORMS':'0'});self.add_upload(data)
            self.assertEqual(self.client.post(reverse('academic_entry_add',args=['chapter']),data).status_code,302)
        self.assertEqual(self.page.entries.filter(title_en='One new chapter').count(),1)
        self.assertEqual(self.page.assets.count(),1)

    def test_reorder_is_owner_scoped_and_does_not_publish(self):
        publish(self.page,self.personal,self.owner);snapshot=self.page.snapshot
        ids=list(self.page.entries.filter(kind='chapter').values_list('pk',flat=True));order=list(reversed(ids))
        response=self.client.post(reverse('academic_reorder'),{'kind':'chapter','order':order,'revision':self.page.revision},HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(response.status_code,200)
        self.assertEqual(list(self.page.entries.filter(kind='chapter').values_list('pk',flat=True)),order)
        self.page.refresh_from_db();self.assertEqual(self.page.snapshot,snapshot)
        self.assertEqual(self.client.post(reverse('academic_reorder'),{'kind':'chapter','order':[999999]}).status_code,400)
        outsider=User.objects.create_user(username='reorder-outsider',is_staff=True);self.client.force_login(outsider)
        self.assertEqual(self.client.post(reverse('academic_reorder'),{'kind':'chapter','order':ids}).status_code,404)

    def test_application_conversion_and_archival_preserve_record_identity(self):
        app=AcademicEntry.objects.create(page=self.page,key='application-conversion',kind='offer',title_en='Pending QA',title_ar='طلب اختبار',subtitle_en='MSc QA',subtitle_ar='ماجستير اختبار',status='application')
        publish(self.page,self.personal,self.owner);before=self.page.entries.count()
        url=reverse('academic_entry_edit',args=['offer',app.pk])
        self.assertEqual(self.client.post(url,{'action':'status','status':'unconditional'}).status_code,302)
        app.refresh_from_db();self.assertEqual(app.status,'unconditional');self.assertEqual(self.page.entries.count(),before)
        self.assertEqual(len(self.client.get(reverse('academic_support')).context['offers']),3)
        publish(self.page,self.personal,self.owner)
        self.assertEqual(len(self.client.get(reverse('academic_support')).context['offers']),4)
        self.client.post(url,{'action':'archive'})
        app.refresh_from_db();self.assertTrue(app.hidden)
        self.assertContains(self.client.get(reverse('academic_dashboard'),{'section':'offers','archived':'1'}),'Pending QA')
        self.assertEqual(self.client.get(reverse('academic_dashboard')).context['counts']['offers'],3)

    def test_metadata_replacement_clones_public_asset_and_rewires_only_drafts(self):
        asset=self.approved_image();chapter=self.page.entries.filter(kind='chapter').first()
        image=AcademicImage.objects.create(entry=chapter,asset=asset)
        publish(self.page,self.personal,self.owner);snapshot=self.page.snapshot
        response=self.client.post(reverse('academic_asset_edit',args=[asset.pk]),{'label':'New metadata','alt_en':'New draft alternative text','alt_ar':'نص بديل جديد','reviewed':'on'})
        self.assertEqual(response.status_code,302)
        image.refresh_from_db();asset.refresh_from_db();self.page.refresh_from_db()
        self.assertNotEqual(image.asset_id,asset.pk);self.assertNotEqual(asset.alt_en,'New draft alternative text')
        self.assertEqual(self.page.snapshot,snapshot)

    def test_remote_storage_needs_no_path_or_public_url(self):
        storage=PathlessStorage();self.owner.user_permissions.add(Permission.objects.get(codename='publish_public_evidence'))
        chapter=self.page.entries.filter(kind='chapter').first()
        with patch.object(AcademicAsset._meta.get_field('file'),'storage',storage),patch.object(AcademicAsset._meta.get_field('thumbnail'),'storage',storage):
            data=self.entry_data(chapter,**{'gallery-TOTAL_FORMS':'1','gallery-INITIAL_FORMS':'0'});self.add_upload(data)
            self.assertEqual(self.client.post(reverse('academic_entry_edit',args=['chapter',chapter.pk]),data).status_code,302)
            image=chapter.gallery.get();self.assertTrue(storage.exists(image.asset.file.name));self.assertTrue(storage.exists(image.asset.thumbnail.name))
            response=self.client.get(reverse('academic_dashboard'),{'section':'media'})
            self.assertEqual(response.status_code,200);self.assertNotContains(response,image.asset.file.name)

    def test_csrf_and_revocation_cannot_be_bypassed(self):
        client=Client(enforce_csrf_checks=True);client.force_login(self.owner)
        self.assertEqual(client.post(reverse('academic_reorder'),{'kind':'chapter','order':[]}).status_code,403)
        asset=self.approved_image();asset.approved=False;asset.save()
        chapter=self.page.entries.filter(kind='chapter').first();image=AcademicImage.objects.create(entry=chapter,asset=asset)
        data=self.entry_data(chapter,**self.gallery_data(chapter));data['gallery-0-alt_en']='Edited revoked image description'
        self.assertEqual(self.client.post(reverse('academic_entry_edit',args=['chapter',chapter.pk]),data).status_code,302)
        image.refresh_from_db();self.assertFalse(image.asset.approved)
        with self.assertRaises(ValidationError):publish(self.page,self.personal,self.owner)

    def test_stale_status_action_does_not_clear_editor_content(self):
        offer=self.page.entries.filter(kind='offer').first()
        response=self.client.post(reverse('academic_entry_edit',args=['offer',offer.pk]),{'action':'status','status':'unconditional','revision':self.page.revision+100})
        self.assertEqual(response.status_code,200)
        self.assertContains(response,'Another editor saved changes')
        self.assertEqual(response.context['form']['title_en'].value(),offer.title_en)
        self.assertEqual(response.context['form']['subtitle_ar'].value(),offer.subtitle_ar)

    def test_dashboard_query_count_does_not_grow_per_chapter(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        with CaptureQueriesContext(connection) as baseline:self.client.get(reverse('academic_dashboard'),{'section':'story'})
        for index in range(10):AcademicEntry.objects.create(page=self.page,key='query-test-'+str(index),kind='chapter',title_en='Query test',title_ar='اختبار الاستعلامات')
        with CaptureQueriesContext(connection) as expanded:self.client.get(reverse('academic_dashboard'),{'section':'story'})
        self.assertLessEqual(len(expanded),len(baseline)+1)

    def test_deleting_unused_record_preserves_another_file_reference(self):
        asset=self.approved_image()
        duplicate=AcademicAsset.objects.create(page=self.page,label='Shared storage key',kind='image',file=asset.file.name,thumbnail=asset.thumbnail.name,approved=True)
        with self.captureOnCommitCallbacks(execute=True):self.client.post(reverse('academic_asset_delete',args=[duplicate.pk]))
        self.assertFalse(AcademicAsset.objects.filter(pk=duplicate.pk).exists())
        self.assertTrue(asset.file.storage.exists(asset.file.name));self.assertTrue(asset.thumbnail.storage.exists(asset.thumbnail.name))

    def test_unrecognized_admission_status_is_preserved_for_owner_review(self):
        item=AcademicEntry.objects.create(page=self.page,key='legacy-status',kind='offer',title_en='Existing record to review',title_ar='سجل موجود للمراجعة',status='estimate')
        response=self.client.get(reverse('academic_dashboard'),{'section':'offers'})
        self.assertEqual(len(response.context['selected_entries']),3)
        self.assertContains(response,'Admission statuses need review')
        self.assertContains(response,'Existing record to review')
        item.refresh_from_db();self.assertEqual(item.status,'estimate');self.assertFalse(item.hidden)
