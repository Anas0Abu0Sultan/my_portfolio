from decimal import Decimal

from django.test import TestCase, override_settings
from django.urls import reverse

from . import test_redesign as fixtures
from . import test_academic_previews as preview_fixtures
from .academic import funding_for, publish
from .models import AcademicEntry


@override_settings(ALLOWED_HOSTS=['testserver'])
class AcademicLayoutTests(TestCase):
    setUp = fixtures.RedesignTests.setUp
    document = preview_fixtures.AcademicPreviewTests.document

    def test_section_order_evidence_groups_and_singular_publication(self):
        document = self.document(generate=False, approved=True)
        entry = self.page.entries.get(key='degree'); entry.asset = document; entry.save()
        publish(self.page, self.personal, self.owner)
        for route in ('academic_support', 'academic_support_ar'):
            response = self.client.get(reverse(route))
            html = response.content.decode()
            offsets = [html.index('id="'+section+'"') for section in ('hero','story','offers','funding','impact','future','contact')]
            self.assertEqual(offsets, sorted(offsets))
            self.assertEqual(len(response.context['evidence_documents']), 1)
            self.assertNotIn(entry.pk, [item['id'] for item in response.context['evidence_statistics']])
            self.assertContains(response, 'class="document-grid"')
            self.assertContains(response, 'class="evidence-statistics"')
            self.assertNotContains(response, document.file.name)
            self.assertContains(response, '<span>01</span>')
            self.assertContains(response, '<span>06</span>')
        response = self.client.get(reverse('academic_support'))
        self.assertEqual(response.context['highlights'][-1]['label'], 'Publication')
        self.assertEqual(response.context['highlights'][-1]['value'], '1')

    def test_relevance_editor_is_bilingual_and_isolated_until_publish(self):
        offer = self.page.entries.filter(kind='offer').first()
        publish(self.page, self.personal, self.owner)
        url = reverse('academic_entry_edit', args=['offer', offer.pk])
        data = {'position': offer.position, 'title_en': offer.title_en, 'title_ar': offer.title_ar,
                'subtitle_en': offer.subtitle_en, 'subtitle_ar': offer.subtitle_ar, 'status': offer.status,
                'relevance_en': 'LOCAL DRAFT research relevance', 'relevance_ar': 'صلة بحثية تجريبية'}
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertContains(self.client.get(url), 'LOCAL DRAFT research relevance')
        self.assertContains(self.client.get(reverse('academic_preview')), 'LOCAL DRAFT research relevance')
        self.assertNotContains(self.client.get(reverse('academic_support')), 'LOCAL DRAFT research relevance')
        self.page.refresh_from_db(); publish(self.page, self.personal, self.owner)
        self.assertContains(self.client.get(reverse('academic_support')), 'LOCAL DRAFT research relevance')
        self.assertContains(self.client.get(reverse('academic_support_ar')), 'صلة بحثية تجريبية')
        self.assertNotIn('_programme_relevance', self.page.snapshot['editorial'])
        # Existing clients may omit the new fields; omission must retain their values.
        data.pop('relevance_en'); data.pop('relevance_ar')
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertContains(self.client.get(url), 'LOCAL DRAFT research relevance')
        data['relevance_en'] = ''
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertNotContains(self.client.get(url), 'LOCAL DRAFT research relevance')
        self.assertContains(self.client.get(reverse('academic_support')), 'LOCAL DRAFT research relevance')

    def test_applications_are_not_admissions_or_funding_choices(self):
        application = AcademicEntry.objects.create(page=self.page,key='pending-local',kind='offer',
            title_en='LOCAL Pending University',title_ar='جامعة تجريبية قيد المراجعة',
            subtitle_en='LOCAL Programme',subtitle_ar='برنامج تجريبي',status='application')
        publish(self.page, self.personal, self.owner)
        response = self.client.get(reverse('academic_support'), {'programme':application.pk})
        self.assertEqual([item['id'] for item in response.context['applications']], [application.pk])
        self.assertNotIn(application.pk, [item['id'] for item in response.context['offers']])
        self.assertNotEqual(response.context['selected_offer']['id'], application.pk)

    def test_funding_keeps_restrictions_and_separates_confirmed_compatible_awards(self):
        base = dict(programme=1,currency='GBP',period='Academic year',source='https://example.test/evidence',checked_on='2026-12-28',status='confirmed')
        entries = [{**base,'id':i,'kind':'cost','amount':amount,'category':category} for i,category,amount in
                   [(1,'tuition','100'),(2,'living','200'),(3,'travel','50')]]
        entries += [{**base,'id':i,'kind':'award','amount':amount,'category':category,'status':status} for i,category,amount,status in
                    [(4,'tuition','150','confirmed'),(5,'','20','confirmed'),(6,'visa','500','confirmed'),(7,'','900','application')]]
        offer = dict(id=1,budget_complete=True,status='conditional')
        result = funding_for(offer,entries)
        self.assertTrue(result['complete']); self.assertEqual(result['gap'],Decimal('230'))
        self.assertEqual([item['id'] for item in result['compatible_awards']],[4,5])
        self.assertEqual([item['id'] for item in result['other_awards']],[6,7])
        for change in ({'amount':None},{'currency':'USD'},{'period':'Monthly'},{'source':''}):
            incomplete = funding_for(offer,[{**entries[0],**change},*entries[1:]])
            self.assertFalse(incomplete['complete']); self.assertNotIn('gap',incomplete)
            self.assertEqual(incomplete['compatible_awards'],[])
