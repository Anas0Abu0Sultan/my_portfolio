from datetime import date

from django.contrib.auth.models import User
from django.urls import reverse
from django.test import TestCase

from .models import Education, Experience, Personal, Project


class AcademicFixtureMixin:
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(pk=2, username='owner', password='test-password')
        cls.personal = Personal.objects.create(user=cls.owner, name='Anas Abu Sultan', title='Software Engineer|Back-End Developer Django', image='', description='I build web applications.', about_me='Software engineering and AI research.', email='owner@example.com', phone='+123456789', address='Gaza, Palestine', date_of_birth=date(2002, 7, 22), freelance='Available', degree="Bachelor's", experience='4 years')
        cls.project = Project.objects.create(user=cls.owner, title='Test Project', description='A platform for project applications.', start_year=date(2024, 1, 1), done_year=date(2024, 5, 1), in_type='Django')
        Experience.objects.create(user=cls.owner, title='Neural Networks Researcher', position='Researcher', company_name='University', location='Gaza', description='Breast cancer study using neural networks.', start_year=date(2023, 9, 1), done_year=date(2023, 11, 1))
        Education.objects.create(user=cls.owner, university='University', start_year=2020, graduated_year=2025, degree="Bachelor's", field_of_study='Computer Systems Engineering', description='Currently in the final stages of pursuing my degree.')


class AcademicRouteTests(AcademicFixtureMixin, TestCase):
    def test_unpublished_page_has_no_public_content(self):
        response=self.client.get('/Anas-Abu-Sultan/academic-support/')
        self.assertEqual(response.status_code,404)
        self.assertNotContains(self.client.get(reverse('home')),'Academic profile ↗')

    def test_owner_dashboard_and_private_preview(self):
        self.client.force_login(self.owner)
        response=self.client.get('/dashboard/academic-support/')
        self.assertContains(response,'Save draft')
        self.assertContains(response,'Publish')
        self.assertEqual(self.client.get('/Anas-Abu-Sultan/academic-support/preview/').status_code,200)
        self.client.logout()
        self.assertEqual(self.client.get('/Anas-Abu-Sultan/academic-support/preview/').status_code,302)

    def page_payload(self,page,**extra):
        fields=('year','request_en','request_ar','lead_en','lead_ar','description_en','description_ar')
        data={key:getattr(page,key) for key in fields}
        data['revision']=page.revision
        data.update(extra)
        return data

    def test_snapshot_draft_isolation_withdrawal_and_crosslink(self):
        from .academic import setup_page
        self.client.force_login(self.owner)
        page=setup_page(self.owner)
        url=reverse('academic_dashboard')
        response=self.client.post(url,self.page_payload(page,action='publish',cross_link='on'))
        self.assertEqual(response.status_code,302)
        response=self.client.get(reverse('academic_support'))
        self.assertContains(response,'Master’s Sponsorship 2027')
        self.assertContains(self.client.get(reverse('home')),'Academic profile ↗')
        page.refresh_from_db()
        self.client.post(url,self.page_payload(page,action='save',lead_en='PRIVATE DRAFT MARKER'))
        self.assertNotContains(self.client.get(reverse('academic_support')),'PRIVATE DRAFT MARKER')
        self.assertContains(self.client.get(reverse('academic_preview')),'PRIVATE DRAFT MARKER')
        self.assertNotContains(self.client.get(reverse('home')),'Academic profile ↗')
        self.assertEqual(self.client.get(reverse('academic_support')).status_code,200)
        self.client.logout()
        public=self.client.get(reverse('academic_support'))
        self.assertNotContains(public,'Academic Support')
        self.assertNotContains(public,'Edit profile')
        self.assertNotContains(public,'private_academic')
        self.assertContains(self.client.get(reverse('academic_support_ar')),'dir="rtl"')
        self.client.force_login(self.owner)
        self.client.post(url,{'action':'unpublish'})
        self.client.logout()
        self.assertEqual(self.client.get(reverse('academic_support')).status_code,404)
        self.assertEqual(self.client.get(reverse('academic_support_ar')).status_code,404)

    def test_setup_idempotence_and_removal_do_not_delete_project(self):
        from .academic import setup_page
        from .models import AcademicEntry
        self.client.force_login(self.owner)
        page=setup_page(self.owner); count=page.entries.count()
        page.lead_en='Keep owner copy';page.save()
        self.assertEqual(setup_page(self.owner).entries.count(),count)
        self.assertEqual(setup_page(self.owner).lead_en,'Keep owner copy')
        entry=AcademicEntry.objects.create(page=page,key='chosen',kind='project',project=self.project)
        self.client.post(reverse('academic_entry_edit',args=['project',entry.pk]),{'action':'remove'})
        self.assertTrue(type(self.project).objects.filter(pk=self.project.pk).exists())
        entry.refresh_from_db();self.assertTrue(entry.hidden)
        self.client.post(reverse('academic_entry_edit',args=['project',entry.pk]),{'action':'restore'})
        entry.refresh_from_db();self.assertFalse(entry.hidden)

    def test_other_users_cannot_preview_or_edit(self):
        from django.contrib.auth.models import User
        self.client.force_login(User.objects.create_user(username='outsider',is_staff=True))
        for name in ('academic_dashboard','academic_preview','academic_asset_add'):
            self.assertEqual(self.client.get(reverse(name)).status_code,404)

    def test_private_asset_unpublished_published_revoked(self):
        import tempfile
        from django.core.files.storage import FileSystemStorage
        from django.core.files.uploadedfile import SimpleUploadedFile
        from unittest.mock import patch
        from .models import AcademicAsset, AcademicEntry
        from .academic import setup_page,publish
        page=setup_page(self.owner)
        with tempfile.TemporaryDirectory() as root, patch.object(AcademicAsset._meta.get_field('file'),'storage',FileSystemStorage(location=root)):
            asset=AcademicAsset.objects.create(page=page,label='Reviewed test copy',kind='document',approved=True,file=SimpleUploadedFile('reviewed.pdf',b'%PDF-1.4\nSafe test copy'))
            url=reverse('academic_asset',args=[asset.pk])
            self.assertEqual(self.client.get(url).status_code,404)
            AcademicEntry.objects.create(page=page,key='doc',kind='evidence',asset=asset,title_en='Test evidence',title_ar='دليل تجريبي')
            publish(page,self.personal,self.owner)
            response=self.client.get(reverse('academic_support'))
            self.assertNotContains(response,asset.file.name)
            self.assertNotContains(response,root)
            self.assertEqual(self.client.get(url).status_code,200)
            asset.approved=False;asset.save()
            self.assertEqual(self.client.get(url).status_code,404)

    def test_separate_evidence_permission_and_csrf(self):
        from django.test import Client
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(reverse('academic_asset_add')).status_code,403)
        client=Client(enforce_csrf_checks=True);client.force_login(self.owner)
        self.assertEqual(client.post(reverse('academic_dashboard'),{'action':'publish'}).status_code,403)


from django.test import SimpleTestCase

class BudgetTests(SimpleTestCase):
    def line(self,kind,amount,category='tuition',status='confirmed',currency='GBP'):
        return dict(kind=kind,amount=amount,category=category,status=status,currency=currency,programme=1,period='2027–28 full year',source='https://example.com/cost',checked_on='2026-12-25')

    def test_incomplete_and_mixed_currency_budgets_hide_gap(self):
        from .academic import funding_for
        self.assertFalse(funding_for({'id':1,'budget_complete':False},[self.line('cost','100')])['complete'])
        result=funding_for({'id':1,'budget_complete':True},[self.line('cost','100'),self.line('cost','200',currency='USD')])
        self.assertFalse(result['complete']);self.assertNotIn('gap',result)

    def test_restricted_awards_apply_only_to_eligible_costs(self):
        from .academic import funding_for
        entries=[self.line('cost','100','tuition'),self.line('cost','300','living'),self.line('award','500','tuition'),self.line('award','200','',status='application')]
        result=funding_for({'id':1,'budget_complete':True},entries)
        self.assertTrue(result['complete']);self.assertEqual(result['gap'],300)
        unrelated=self.line('cost','9999');unrelated['programme']=2
        self.assertEqual(funding_for({'id':1,'budget_complete':True},entries+[unrelated])['gap'],300)


class MissingAcademicMediaTests(AcademicFixtureMixin, TestCase):
    def test_missing_portrait_is_not_emitted_in_page_or_metadata(self):
        from .academic import setup_page,publish
        self.personal.image='images/missing-public-portrait.jpg';self.personal.save()
        page=setup_page(self.owner);publish(page,self.personal,self.owner)
        response=self.client.get(reverse('academic_support'))
        self.assertNotContains(response,'missing-public-portrait.jpg')
