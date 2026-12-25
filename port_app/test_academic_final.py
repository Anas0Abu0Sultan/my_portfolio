from decimal import Decimal
from django.test import TestCase,override_settings,Client
from django.contrib.auth.models import User
from django.urls import reverse
from . import test_redesign as fixtures
from .models import AcademicEntry,AcademicAsset,AcademicImage
from .academic import publish,referenced_asset_ids


@override_settings(ALLOWED_HOSTS=['testserver'],EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class FinalAcademicTests(TestCase):
    setUp=fixtures.RedesignTests.setUp
    approved_image=fixtures.RedesignTests.approved_image

    def offer_data(self):
        return {'title_en':'Future University','title_ar':'جامعة مستقبلية','subtitle_en':'MSc Health Computing','subtitle_ar':'ماجستير الحوسبة الصحية','country_en':'United Kingdom','country_ar':'المملكة المتحدة','intake':'September 2028','status':'conditional','amount':'12500.00','currency':'GBP','period':'2028–29 academic year','position':'5'}

    def test_offer_create_edit_archive_restore_delete_keeps_funding_and_assets(self):
        response=self.client.post(reverse('academic_entry_add',args=['offer']),self.offer_data())
        self.assertEqual(response.status_code,302)
        offer=self.page.entries.get(title_en='Future University')
        self.assertEqual(offer.country_ar,'المملكة المتحدة');self.assertEqual(offer.amount,Decimal('12500'))
        data=self.offer_data();data.update(status='unconditional',title_en='Updated University')
        self.assertEqual(self.client.post(reverse('academic_entry_edit',args=['offer',offer.pk]),data).status_code,302)
        asset=self.approved_image();offer.logo=asset;offer.save()
        cost=AcademicEntry.objects.create(page=self.page,key='tuition-test',kind='cost',programme=offer,title_en='Tuition',title_ar='رسوم',amount=100,currency='GBP',period='year',status='confirmed')
        award=AcademicEntry.objects.create(page=self.page,key='award-test',kind='award',programme=offer,title_en='Award',title_ar='منحة',amount=50,status='application')
        other=self.page.entries.filter(kind='offer').exclude(pk=offer.pk).first()
        other_cost=AcademicEntry.objects.create(page=self.page,key='other-cost',kind='cost',programme=other,title_en='Other',title_ar='أخرى')
        publish(self.page,self.personal,self.owner)
        edit=reverse('academic_entry_edit',args=['offer',offer.pk])
        self.client.post(edit,{'action':'archive'})
        offer.refresh_from_db();self.assertTrue(offer.hidden)
        self.page.refresh_from_db();self.assertFalse(any(e['id']==offer.pk for e in self.page.snapshot['entries']))
        self.assertContains(self.client.get(reverse('academic_dashboard')),'Archived')
        self.client.post(edit,{'action':'restore'})
        offer.refresh_from_db();self.assertFalse(offer.hidden)
        self.page.refresh_from_db();self.assertFalse(any(e['id']==offer.pk for e in self.page.snapshot['entries']))
        publish(self.page,self.personal,self.owner)
        url=reverse('academic_offer_delete',args=[offer.pk])
        self.assertEqual(self.client.get(url).status_code,200);self.assertTrue(AcademicEntry.objects.filter(pk=offer.pk).exists())
        self.client.post(url,{'confirm':'wrong'});self.assertTrue(AcademicEntry.objects.filter(pk=offer.pk).exists())
        self.assertEqual(self.client.post(url,{'confirm':str(offer.pk)}).status_code,302)
        cost.refresh_from_db();award.refresh_from_db();other_cost.refresh_from_db()
        self.assertIsNone(cost.programme_id);self.assertIsNone(award.programme_id);self.assertEqual(other_cost.programme_id,other.pk)
        self.assertTrue(AcademicAsset.objects.filter(pk=asset.pk).exists());self.assertTrue(asset.file.storage.exists(asset.file.name))
        self.page.refresh_from_db();self.assertFalse(any(e['id']==offer.pk for e in self.page.snapshot['entries']))
        self.assertTrue(self.page.published)

    def test_offer_delete_requires_owner_and_csrf(self):
        offer=self.page.entries.filter(kind='offer').first();url=reverse('academic_offer_delete',args=[offer.pk])
        csrf=Client(enforce_csrf_checks=True);csrf.force_login(self.owner)
        self.assertEqual(csrf.post(url,{'confirm':offer.pk}).status_code,403)
        self.client.force_login(User.objects.create_user(username='not-owner',is_staff=True))
        self.assertEqual(self.client.post(url,{'confirm':offer.pk}).status_code,404)
        self.assertTrue(AcademicEntry.objects.filter(pk=offer.pk).exists())

    def test_document_cover_privacy_approval_revocation_and_no_fake_preview(self):
        cover=self.approved_image()
        from django.core.files.uploadedfile import SimpleUploadedFile
        document=AcademicAsset.objects.create(page=self.page,label='REVIEWED TEST PDF',kind='document',approved=True,content_type='application/pdf',file=SimpleUploadedFile('reviewed.pdf',b'%PDF-1.4\n/Type /Catalog\n%%EOF'))
        entry=self.page.entries.get(key='degree');entry.asset=document;entry.document_cover=cover;entry.save()
        cover_url=reverse('academic_asset',args=[cover.pk]);document_url=reverse('academic_asset',args=[document.pk])
        self.client.logout();self.assertEqual(self.client.get(cover_url).status_code,404)
        publish(self.page,self.personal,self.owner)
        response=self.client.get(reverse('academic_support'))
        self.assertContains(response,cover_url+'?variant=thumbnail');self.assertContains(response,document_url)
        self.assertNotContains(response,document.file.name);self.assertNotContains(response,str(self.root))
        self.assertIn(cover.pk,referenced_asset_ids(self.page.snapshot))
        response=self.client.get(document_url);self.assertEqual(response.status_code,200);self.assertTrue(response['Content-Disposition'].startswith('attachment'))
        cover.approved=False;cover.save()
        self.assertEqual(self.client.get(cover_url).status_code,404)
        response=self.client.get(reverse('academic_support'));self.assertNotContains(response,cover_url+'?variant=thumbnail')
        document.approved=False;document.save();self.assertEqual(self.client.get(document_url).status_code,404)

    def test_work_gallery_reuses_saved_image_controls(self):
        asset=self.approved_image();work=self.page.entries.filter(kind='work').first()
        response=self.client.post(reverse('academic_gallery',args=[work.pk]),{'gallery-TOTAL_FORMS':'1','gallery-INITIAL_FORMS':'0','gallery-0-asset':asset.pk,'gallery-0-position':'0','gallery-0-caption_en':'Reviewed work image','gallery-0-caption_ar':'صورة عمل معتمدة'})
        self.assertEqual(response.status_code,302);self.assertEqual(work.gallery.count(),1)
        publish(self.page,self.personal,self.owner)
        response=self.client.get(reverse('academic_support'))
        self.assertContains(response,'Reviewed work image')
        self.assertNotContains(response,'data-motion-toggle')
        self.assertContains(response,'data-theme-toggle')
        self.assertEqual(self.page.entries.filter(kind='chapter').count(),6)
