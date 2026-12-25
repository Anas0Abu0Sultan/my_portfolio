from unittest.mock import patch
from django.test import TestCase,override_settings
from django.urls import reverse
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from . import test_redesign as fixtures
from .models import AcademicAsset
from .academic import publish


@override_settings(ALLOWED_HOSTS=['testserver'],EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class AcademicPolishTests(TestCase):
    setUp=fixtures.RedesignTests.setUp

    def message(self,language='en'):
        return dict(name='Local QA sponsor',email='qa@example.com',phone='+12345678',project='Test organization',subject='Discuss study',message='Local test message only',language=language)

    def test_contact_contains_two_distinct_columns_and_selected_backgrounds(self):
        publish(self.page,self.personal,self.owner)
        response=self.client.get(reverse('academic_support'))
        self.assertContains(response,'class="contact-information"')
        self.assertContains(response,'aria-labelledby="academic-enquiry-title"')
        self.assertContains(response,'class="academic-curtain"')
        self.assertContains(response,'data-neural-section',count=2)
        self.assertNotContains(response,'data-motion-toggle')
        self.assertContains(response,'data-theme-toggle')
        self.assertEqual(self.page.entries.filter(kind='chapter').count(),6)

    def test_contact_success_keeps_all_fields_and_existing_recipient(self):
        publish(self.page,self.personal,self.owner)
        response=self.client.post(reverse('academic_contact'),self.message(),follow=True)
        self.assertContains(response,'Thank you. Your message has been sent.')
        self.assertEqual(len(mail.outbox),1)
        self.assertEqual(mail.outbox[0].to,['approved@example.com'])
        self.assertIn('Phone: +12345678',mail.outbox[0].body)
        self.assertIn('Organization: Test organization',mail.outbox[0].body)
        self.assertContains(response,'contact-information')

    def test_contact_error_keeps_programme_language_and_user_edits(self):
        publish(self.page,self.personal,self.owner)
        offer=self.page.entries.filter(kind='offer').last()
        data=self.message('ar');data.update(programme=str(offer.pk),email='invalid')
        response=self.client.post(reverse('academic_contact'),data)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.context['selected_offer']['id'],offer.pk)
        self.assertContains(response,'dir="rtl"')
        self.assertContains(response,'Test organization')
        self.assertFalse(mail.outbox)
        data['email']='qa@example.com'
        with patch('django.core.mail.EmailMessage.send',side_effect=OSError('SMTP unavailable')):
            response=self.client.post(reverse('academic_contact'),data)
        self.assertContains(response,'Unable to send')
        self.assertContains(response,'Local test message only')

    def test_pdf_preview_and_download_both_enforce_publication_and_approval(self):
        document=AcademicAsset.objects.create(page=self.page,label='REVIEWED LOCAL TEST',kind='document',approved=True,content_type='application/pdf',file=SimpleUploadedFile('test.pdf',b'%PDF-1.4\n/Type /Catalog\n%%EOF'))
        url=reverse('academic_asset',args=[document.pk])
        self.client.logout();self.assertEqual(self.client.get(url+'?view=1').status_code,404)
        entry=self.page.entries.get(key='degree');entry.asset=document;entry.save()
        publish(self.page,self.personal,self.owner)
        response=self.client.get(url+'?view=1')
        self.assertEqual(response.status_code,200)
        self.assertTrue(response['Content-Disposition'].startswith('inline'))
        self.assertEqual(response['Content-Type'],'application/pdf')
        self.assertIn('sandbox',response['Content-Security-Policy'])
        self.assertTrue(self.client.get(url)['Content-Disposition'].startswith('attachment'))
        document.approved=False;document.save()
        self.assertEqual(self.client.get(url+'?view=1').status_code,404)
