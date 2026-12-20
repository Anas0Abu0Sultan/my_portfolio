from datetime import date
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core import mail
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from .forms import ContactForm
from .models import Education, Experience, Personal, Project, Skill
from .presentation import clean_biography, group_skills, split_experiences, safe_external_url, profile_evidence


class PresentationTests(SimpleTestCase):
    def test_research_is_separate_without_losing_training(self):
        research = Experience(title='Neural Networks Researcher', position='Researcher', description='Breast cancer research')
        training = Experience(title='Django Technical Training', position='Developer Trainee')
        work = Experience(title='Backend Engineer', position='Engineer')
        professional, publications = split_experiences([work, research, training])
        self.assertEqual(professional, [work, training])
        self.assertEqual(publications, [research])

    def test_groups_only_available_skills_and_retains_unknown_skills(self):
        skills = [Skill(name=name) for name in ['Django', 'PostgreSQL', 'Docker', 'HTML, CSS &JS', 'New technology']]
        groups = {group['name']: group['skills'] for group in group_skills(skills)}
        self.assertIn(skills[0], groups['Backend engineering'])
        self.assertIn(skills[1], groups['Databases'])
        self.assertIn(skills[2], groups['Infrastructure'])
        self.assertIn(skills[3], groups['Frontend'])
        self.assertIn(skills[4], groups['Other technologies'])
        self.assertNotIn('Nginx', str(groups))

    def test_superseded_student_status_is_removed_without_changing_record(self):
        person = Personal(name='Example Engineer', description='Example Engineer a Computer Systems Engineering student at Example University and a skilled Back-End Developer specializing in Django. My technical expertise spans Python and Neural Networks.')
        text = clean_biography(person.description, person.name)
        self.assertNotIn('student', text)
        self.assertIn('Django', text)
        self.assertIn('student', person.description)

    def test_spacing_variant_of_name_keeps_verified_metadata(self):
        self.assertTrue(profile_evidence(Personal(name='Anas Abusultan'))['publications'])
        self.assertEqual(profile_evidence(Personal(name='A different person')), {})

    def test_old_biography_name_does_not_restore_student_status(self):
        text = clean_biography('Anas Abu Sultan a Computer Systems Engineering student at University and a skilled Back-End Developer specializing in Django.', 'Anas Abusultan')
        self.assertNotIn('student', text)
        self.assertIn('Django', text)

    def test_invalid_widget_references_its_error_text(self):
        from django.template.loader import render_to_string
        form = ContactForm({'email': 'invalid'})
        html = render_to_string('components/form_fields.html', {'form': form})
        self.assertIn('aria-describedby="id_email_error"', html)

    def test_external_links_reject_unsafe_and_relative_values(self):
        for url in ['javascript:alert(1)', 'data:text/html,x', '//example.com', '/projects/', 'https://user:password@example.com']:
            self.assertEqual(safe_external_url(url), '')
        self.assertEqual(safe_external_url('https://example.com/paper'), 'https://example.com/paper')


@override_settings(ALLOWED_HOSTS=['testserver'], EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class PortfolioTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(pk=2, username='owner', password='test-password')
        cls.personal = Personal.objects.create(user=cls.owner, name='Anas Abu Sultan', title='Software Engineer|Back-End Developer Django', image='', description='I build web applications.', about_me='Software engineering and AI research.', email='owner@example.com', phone='+123456789', address='Gaza, Palestine', date_of_birth=date(2002, 7, 22), freelance='Available', degree="Bachelor's", experience='4 years')
        cls.project = Project.objects.create(user=cls.owner, title='Test Project', description='A platform for project applications.', start_year=date(2024, 1, 1), done_year=date(2024, 5, 1), in_type='Django')
        Experience.objects.create(user=cls.owner, title='Neural Networks Researcher', position='Researcher', company_name='University', location='Gaza', description='Breast cancer study using neural networks.', start_year=date(2023, 9, 1), done_year=date(2023, 11, 1))
        Education.objects.create(user=cls.owner, university='University', start_year=2020, graduated_year=2025, degree="Bachelor's", field_of_study='Computer Systems Engineering', description='Currently in the final stages of pursuing my degree.')

    def valid_message(self):
        return dict(name='A reviewer', email='reviewer@example.com', phone='', project='University', subject='Research collaboration', message='I would like to discuss your work.')

    def test_home_and_project_render_without_optional_media(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Research &amp; publications')
        self.assertNotContains(response, 'currently pursuing')
        self.assertNotContains(response, 'Download CV')
        self.assertNotContains(response, 'Top 10%')
        self.assertContains(response, reverse('project_detail', args=[self.project.pk]))
        response = self.client.get(reverse('project_detail', args=[self.project.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Project')
        self.assertNotContains(response, 'detail-cover')

    def test_contact_get_redirects_to_complete_home(self):
        response = self.client.get(reverse('contact'))
        self.assertRedirects(response, reverse('home') + '#contact')

    @patch('port_app.views.send_mail')
    def test_invalid_contact_does_not_send_and_retains_input(self, send_mail):
        values = self.valid_message()
        values['email'] = 'invalid'
        response = self.client.post(reverse('contact'), values)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Enter a valid email address.')
        self.assertContains(response, 'Research collaboration')
        self.assertContains(response, 'Test Project')
        send_mail.assert_not_called()

    def test_valid_contact_sends_only_to_test_outbox(self):
        response = self.client.post(reverse('contact'), self.valid_message())
        self.assertRedirects(response, reverse('home') + '#contact')
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('A reviewer', mail.outbox[0].body)
        self.assertEqual(mail.outbox[0].from_email, 'reviewer@example.com')

    @patch('port_app.views.send_mail', side_effect=OSError('SMTP unavailable'))
    def test_email_failure_shows_feedback_and_keeps_message(self, send_mail):
        response = self.client.post(reverse('contact'), self.valid_message())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Your message could not be sent')
        self.assertContains(response, 'I would like to discuss your work.')

    def test_contact_success_feedback_appears_near_the_form(self):
        response = self.client.post(reverse('contact'), self.valid_message(), follow=True)
        html = response.content.decode()
        self.assertIn('Your message has been sent successfully!', html[html.index('id="contact"'):])

    def test_contact_rejects_header_injection(self):
        values = self.valid_message()
        values['subject'] = 'Hello\r\nBcc: other@example.com'
        self.assertFalse(ContactForm(values).is_valid())

    def test_owner_controls_are_hidden_from_other_accounts(self):
        self.client.force_login(User.objects.create_user(username='visitor'))
        response = self.client.get(reverse('home'))
        self.assertNotContains(response, reverse('update_project', args=[self.project.pk]))
        self.client.force_login(self.owner)
        response = self.client.get(reverse('home'))
        self.assertContains(response, reverse('update_project', args=[self.project.pk]))

    def test_research_owner_actions_and_supporting_documents_are_preserved(self):
        research = Experience.objects.get(position='Researcher')
        research.link = 'https://example.com/research-certificate'
        research.save(update_fields=['link'])
        self.client.force_login(self.owner)
        response = self.client.get(reverse('home'))
        self.assertContains(response, research.link)
        self.assertContains(response, reverse('delete_experience', args=[research.pk]))

    def test_current_database_changes_remain_visible(self):
        self.project.title = 'Renamed project'
        self.project.description = 'An updated description from the portfolio editor.'
        self.project.save()
        response = self.client.get(reverse('home'))
        self.assertContains(response, 'Renamed project')
        self.assertContains(response, 'An updated description from the portfolio editor.')

    def test_owner_management_and_auth_pages_render(self):
        self.client.force_login(self.owner)
        targets = [
            reverse('update_personal_info', args=[self.personal.pk]),
            reverse('add_project'), reverse('update_project', args=[self.project.pk]),
            reverse('add_project_image', args=[self.project.pk]),
            reverse('add_experience'), reverse('add_skill'), reverse('add_service'),
        ]
        for target in targets:
            with self.subTest(target=target):
                response = self.client.get(target)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'portfolio.css')
                self.assertContains(response, 'csrfmiddlewaretoken')

    def test_contact_requires_csrf(self):
        from django.test import Client
        response = Client(enforce_csrf_checks=True).post(reverse('contact'), self.valid_message())
        self.assertEqual(response.status_code, 403)

    def test_invalid_owner_forms_keep_errors_and_values(self):
        self.client.force_login(self.owner)
        research = Experience.objects.get(position='Researcher')
        education = Education.objects.get(user=self.owner)
        cases = [
            (reverse('update_experience', args=[research.pk]), {'title': 'Keep this title'}),
            (reverse('update_education', args=[education.pk]), {'university': 'Keep this university'}),
            (reverse('add_service'), {'name': 'Keep this service'}),
        ]
        for url, data in cases:
            with self.subTest(url=url):
                response = self.client.post(url, data)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'This field is required.')
                self.assertContains(response, next(iter(data.values())))
