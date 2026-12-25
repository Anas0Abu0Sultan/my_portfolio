import json
import tempfile
from datetime import date
from io import BytesIO,StringIO
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from django.contrib.auth.models import User,Permission
from django.core import mail
from django.core.management import call_command,CommandError
from django.core.files.storage import FileSystemStorage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase,override_settings
from django.urls import reverse
from .models import Personal,Project,AcademicPage,AcademicEntry,AcademicAsset,AcademicImage,Skill
from .academic import setup_page,publish,funding_for


def picture(name='reviewed.png'):
    out=BytesIO();Image.new('RGB',(120,100),'teal').save(out,'PNG')
    return SimpleUploadedFile(name,out.getvalue(),content_type='image/png')


@override_settings(ALLOWED_HOSTS=['testserver'],EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class RedesignTests(TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        storage=FileSystemStorage(location=self.root/'private')
        self.enterContext(patch.object(AcademicAsset._meta.get_field('file'),'storage',storage))
        self.enterContext(patch.object(AcademicAsset._meta.get_field('thumbnail'),'storage',storage))
        self.owner=User.objects.create_user(pk=17,username='redesign-owner')
        self.personal=Personal.objects.create(user=self.owner,name='Anas Abusultan',date_of_birth=date(2000,1,1),email='approved@example.com',image='')
        self.project=Project.objects.create(user=self.owner,title='Owner project',description='Existing project content',start_year=date.today(),done_year=date.today())
        self.page=setup_page(self.owner)
        self.client.force_login(self.owner)

    def approved_image(self):
        self.owner.user_permissions.add(Permission.objects.get(codename='publish_public_evidence'))
        response=self.client.post(reverse('academic_asset_add'),{'label':'Reviewed test image','kind':'image','file':picture(),'alt_en':'Safe test image','alt_ar':'صورة اختبار','reviewed':'on'})
        self.assertEqual(response.status_code,302)
        return self.page.assets.latest('pk')

    def test_owner_not_numeric_and_original_routes_work(self):
        self.assertEqual(self.client.get(reverse('home')).status_code,200)
        self.assertEqual(self.client.get(reverse('academic_dashboard')).status_code,200)
        other=User.objects.create_user(username='other',is_staff=True)
        skill=Skill.objects.create(user=self.owner,name='Python',proficiency=90)
        self.client.force_login(other)
        self.assertEqual(self.client.post(reverse('update_personal_info',args=[self.personal.pk]),{'name':'hijack'}).status_code,404)
        self.assertEqual(self.client.post(reverse('delete_skill',args=[skill.pk]),{'confirm':skill.pk}).status_code,404)
        self.assertEqual(self.client.get(reverse('academic_preview')).status_code,404)
        self.assertTrue(Skill.objects.filter(pk=skill.pk).exists())

    def test_delete_get_and_logout_get_do_not_mutate(self):
        skill=Skill.objects.create(user=self.owner,name='Python',proficiency=90)
        self.assertEqual(self.client.get(reverse('delete_skill',args=[skill.pk])).status_code,200)
        self.assertTrue(Skill.objects.filter(pk=skill.pk).exists())
        self.client.get(reverse('logout'))
        self.assertEqual(self.client.get(reverse('academic_dashboard')).status_code,200)

    def test_private_upload_thumbnail_mime_and_extension(self):
        asset=self.approved_image()
        self.assertTrue(asset.thumbnail)
        self.assertEqual(asset.content_type,'image/png')
        publish(self.page,self.personal,self.owner)
        self.client.logout()
        self.assertEqual(self.client.get(reverse('academic_asset',args=[asset.pk])).status_code,404)
        self.client.force_login(self.owner)
        response=self.client.post(reverse('academic_asset_add'),{'label':'Wrong extension','kind':'image','file':picture('bad.html'),'alt_en':'Test','alt_ar':'اختبار','reviewed':'on'})
        self.assertContains(response,'File extension must match')
        self.assertEqual(self.page.assets.count(),1)

    def test_gallery_edit_and_published_draft_isolation(self):
        old=self.approved_image();chapter=self.page.entries.filter(kind='chapter').first()
        gallery=AcademicImage.objects.create(entry=chapter,asset=old,caption_en='Published caption',position=0)
        publish(self.page,self.personal,self.owner)
        new=self.approved_image()
        data={'gallery-TOTAL_FORMS':'2','gallery-INITIAL_FORMS':'1','gallery-0-id':str(gallery.pk),'gallery-0-entry':chapter.pk,'gallery-0-asset':new.pk,'gallery-0-position':'1','gallery-0-caption_en':'Private caption','gallery-1-asset':old.pk,'gallery-1-position':'0','gallery-1-caption_ar':'تعليق'}
        response=self.client.post(reverse('academic_gallery',args=[chapter.pk]),data)
        self.assertEqual(response.status_code,302)
        self.assertEqual(chapter.gallery.count(),2)
        self.client.logout()
        response=self.client.get(reverse('academic_support'))
        self.assertContains(response,'Published caption')
        self.assertNotContains(response,'Private caption')
        self.assertNotContains(response,reverse('academic_asset',args=[new.pk]))
        self.assertEqual(self.client.get(reverse('academic_asset',args=[new.pk])).status_code,404)
        response=self.client.get(reverse('academic_asset',args=[old.pk])+'?variant=thumbnail')
        self.assertEqual(response['Content-Type'],'image/webp')

    def test_identity_contact_and_copy_stay_in_snapshot(self):
        self.page.editorial={'en':{'identity':'Reviewed identity'}};self.page.save()
        publish(self.page,self.personal,self.owner)
        self.personal.email='private-edit@example.com';self.personal.save()
        self.page.editorial={'en':{'identity':'Private identity'}};self.page.save()
        self.client.logout()
        response=self.client.get(reverse('academic_support'))
        self.assertContains(response,'Reviewed identity')
        self.assertNotContains(response,'Private identity')
        self.assertContains(response,'approved@example.com')
        self.assertNotContains(response,'private-edit@example.com')

    def test_publish_requires_bilingual_visible_items(self):
        entry=self.page.entries.first();entry.title_ar='';entry.save()
        from django.core.exceptions import ValidationError
        with self.assertRaises(ValidationError):publish(self.page,self.personal,self.owner)
        self.page.refresh_from_db();self.assertFalse(self.page.published)

    def test_contact_uses_existing_form_and_published_recipient(self):
        publish(self.page,self.personal,self.owner)
        self.client.logout()
        response=self.client.post(reverse('academic_contact'),{'name':'Sponsor','email':'sponsor@example.com','subject':'Support','message':'An academic enquiry','language':'ar'})
        self.assertEqual(response.status_code,302)
        self.assertEqual(len(mail.outbox),1)
        self.assertEqual(mail.outbox[0].to,['approved@example.com'])
        self.assertEqual(mail.outbox[0].reply_to,['sponsor@example.com'])
        response=self.client.post(reverse('academic_contact'),{'name':'Retain text','email':'invalid'})
        self.assertContains(response,'Retain text')

    def test_transfer_dry_run_conflicts_and_idempotence(self):
        path=self.root/'academic.json';out=StringIO()
        call_command('academic_transfer','export',str(path),owner=self.owner.username,stdout=out)
        original=self.project.description
        before=self.page.entries.count()
        call_command('academic_transfer','import',str(path),owner=self.owner.username,dry_run=True,stdout=out)
        call_command('academic_transfer','import',str(path),owner=self.owner.username,stdout=out)
        call_command('academic_transfer','import',str(path),owner=self.owner.username,stdout=out)
        self.assertEqual(self.page.entries.count(),before)
        payload=json.loads(path.read_text());payload['page']['lead_en']='Imported draft only';path.write_text(json.dumps(payload))
        with self.assertRaises(CommandError):call_command('academic_transfer','import',str(path),owner=self.owner.username,stdout=out)
        call_command('academic_transfer','import',str(path),owner=self.owner.username,update=True,dry_run=True,stdout=out)
        self.page.refresh_from_db();self.assertNotEqual(self.page.lead_en,'Imported draft only')
        call_command('academic_transfer','import',str(path),owner=self.owner.username,update=True,stdout=out)
        self.page.refresh_from_db();self.assertEqual(self.page.lead_en,'Imported draft only');self.assertFalse(self.page.published)
        self.project.refresh_from_db();self.assertEqual(self.project.description,original)

    def test_mixed_periods_never_produce_a_gap(self):
        base=dict(programme=1,currency='GBP',amount='100',source='https://example.com',checked_on='2026-01-01',category='tuition',status='confirmed')
        result=funding_for({'id':1,'budget_complete':True},[{**base,'kind':'cost','period':'Annual'},{**base,'kind':'award','period':'Monthly'}])
        self.assertFalse(result['complete']);self.assertNotIn('gap',result)

    def test_transferred_file_is_private_until_review_and_repeat_is_idempotent(self):
        asset=self.approved_image()
        chapter=self.page.entries.filter(kind='chapter').first()
        AcademicImage.objects.create(entry=chapter,asset=asset,caption_en='Safe copy')
        path=self.root/'with-image.json';out=StringIO()
        call_command('academic_transfer','export',str(path),owner=self.owner.username,stdout=out)
        payload=json.loads(path.read_text())
        # A new immutable copy may be imported; identities are explicit UUIDs, never file paths.
        from uuid import uuid4
        old_key=payload['assets'][0]['key'];new_key=str(uuid4());payload['assets'][0]['key']=new_key
        for entry in payload['entries']:
            for image in entry['gallery']:
                if image['asset']==old_key:image['asset']=new_key
        path.write_text(json.dumps(payload))
        call_command('academic_transfer','import',str(path),owner=self.owner.username,update=True,dry_run=True,stdout=out)
        self.assertEqual(self.page.assets.count(),1)
        call_command('academic_transfer','import',str(path),owner=self.owner.username,update=True,stdout=out)
        imported=self.page.assets.get(transfer_key=new_key)
        self.assertFalse(imported.approved);self.assertTrue(imported.thumbnail)
        before=self.page.assets.count()
        call_command('academic_transfer','import',str(path),owner=self.owner.username,stdout=out)
        self.assertEqual(self.page.assets.count(),before)
        response=self.client.post(reverse('academic_asset_approve',args=[imported.pk]),{'reviewed':'yes'})
        self.assertEqual(response.status_code,302)
        imported.refresh_from_db();self.assertTrue(imported.approved)

    def test_failed_upload_cleans_files_and_preserves_edits(self):
        self.owner.user_permissions.add(Permission.objects.get(codename='publish_public_evidence'))
        with patch('port_app.media.thumbnail',side_effect=OSError('offline')):
            with self.captureOnCommitCallbacks(execute=True):
                response=self.client.post(reverse('academic_asset_add'),{'label':'Keep this label','kind':'image','file':picture(),'alt_en':'Safe','alt_ar':'آمن','reviewed':'on'})
        self.assertContains(response,'Upload failed')
        self.assertContains(response,'Keep this label')
        self.assertFalse(self.page.assets.exists())
        self.assertEqual(len([p for p in (self.root/'private').rglob('*') if p.is_file()]),0)

    def test_staff_cannot_edit_another_personal_record_in_admin(self):
        other=User.objects.create_user(username='staff-editor',is_staff=True)
        other.user_permissions.add(Permission.objects.get(codename='change_personal'))
        self.client.force_login(other)
        response=self.client.get(reverse('admin:port_app_personal_change',args=[self.personal.pk]))
        self.assertRedirects(response,reverse('admin:index'),fetch_redirect_response=False)

    def test_removing_all_gallery_images_does_not_restore_legacy_primary(self):
        asset=self.approved_image();chapter=self.page.entries.filter(kind='chapter').first()
        chapter.asset=asset;chapter.save()
        image=AcademicImage.objects.create(entry=chapter,asset=asset)
        response=self.client.post(reverse('academic_gallery',args=[chapter.pk]),{'gallery-TOTAL_FORMS':'1','gallery-INITIAL_FORMS':'1','gallery-0-id':image.pk,'gallery-0-entry':chapter.pk,'gallery-0-asset':asset.pk,'gallery-0-position':'0','gallery-0-DELETE':'on'})
        self.assertEqual(response.status_code,302)
        chapter.refresh_from_db();self.assertIsNone(chapter.asset_id);self.assertFalse(chapter.gallery.exists())
