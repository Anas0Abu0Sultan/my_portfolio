import tempfile
from datetime import date
from io import BytesIO
from PIL import Image
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from .models import Project, ProjectImage, Personal


def picture(name='image.png'):
    data = BytesIO()
    Image.new('RGB', (80, 60), 'navy').save(data, 'PNG')
    return SimpleUploadedFile(name, data.getvalue(), content_type='image/png')


@override_settings(ALLOWED_HOSTS=['testserver'])
class MediaTests(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.settings_override = override_settings(MEDIA_ROOT=self.tmp.name)
        self.settings_override.enable()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.settings_override.disable)
        self.owner = User.objects.create_user(pk=2, username='owner')
        Personal.objects.create(user=self.owner, name='Test Owner', date_of_birth=date(2000,1,1))
        self.project = Project.objects.create(user=self.owner, title='Safe test project', description='Keep description', start_year=date(2024,1,1), done_year=date(2024,2,1))
        self.images = [ProjectImage.objects.create(project=self.project, image=picture(n+'.png')) for n in 'ABC']
        self.url = reverse('add_project_image', args=[self.project.pk])
        self.client.force_login(self.owner)

    def payload(self):
        data = {'images-TOTAL_FORMS':'3', 'images-INITIAL_FORMS':'3', 'images-MIN_NUM_FORMS':'0', 'images-MAX_NUM_FORMS':'30'}
        for i, image in enumerate(self.images):
            data.update({f'images-{i}-id':str(image.pk), f'images-{i}-project':str(self.project.pk), f'images-{i}-position':str(i), f'images-{i}-caption':'', f'images-{i}-alt_text':f'Image {i}'})
        return data

    def test_exact_screen_lists_existing_images_and_explicit_removal(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'Manage screenshots')
        self.assertContains(response, f'images-0-id')
        data = self.payload()
        data['images-1-DELETE'] = 'on'
        self.assertEqual(self.client.post(self.url, data).status_code, 302)
        self.assertEqual(list(self.project.images.values_list('pk',flat=True)), [self.images[0].pk,self.images[2].pk])
        self.project.refresh_from_db()
        self.assertEqual(self.project.description, 'Keep description')

    def test_other_account_cannot_edit_or_delete(self):
        self.client.force_login(User.objects.create_user(username='other'))
        self.assertEqual(self.client.get(self.url).status_code,404)
        self.assertEqual(self.client.post(reverse('delete_project',args=[self.project.pk])).status_code,404)

    def test_get_cannot_delete_project(self):
        self.assertEqual(self.client.get(reverse('delete_project',args=[self.project.pk])).status_code,200)
        self.assertTrue(Project.objects.filter(pk=self.project.pk).exists())

    def test_replace_order_cover_remove_all_and_add_again(self):
        data = self.payload()
        data.update({'images-0-image': picture('replacement.png'), 'images-0-position': '2', 'images-2-position':'0', 'images-2-is_cover':'on'})
        self.assertEqual(self.client.post(self.url,data).status_code,302)
        self.images[0].refresh_from_db()
        self.assertIn('/managed/',self.images[0].image.name)
        self.assertTrue(self.images[0].thumbnail)
        self.project.refresh_from_db()
        self.assertEqual(self.project.cover_image.name,self.images[2].image.name)
        data=self.payload()
        for i in range(3): data[f'images-{i}-DELETE']='on'
        self.assertEqual(self.client.post(self.url,data).status_code,302)
        self.assertFalse(self.project.images.exists())
        self.project.refresh_from_db()
        self.assertFalse(self.project.cover_image)
        self.assertEqual(self.client.post(self.url,{'images-TOTAL_FORMS':'1','images-INITIAL_FORMS':'0','images-0-image':picture(),'images-0-position':'0'}).status_code,302)
        self.assertEqual(self.project.images.count(),1)

    def test_omission_and_cross_project_ids_never_delete(self):
        data=self.payload(); del data['images-1-id']
        self.assertEqual(self.client.post(self.url,data).status_code,200)
        self.assertEqual(self.project.images.count(),3)
        other=Project.objects.create(user=self.owner,title='Other',start_year=date.today(),done_year=date.today())
        image=ProjectImage.objects.create(project=other,image=picture())
        data=self.payload();data['images-1-id']=str(image.pk);data['images-1-DELETE']='on'
        self.assertEqual(self.client.post(self.url,data).status_code,200)
        self.assertTrue(ProjectImage.objects.filter(pk=image.pk).exists())
        self.assertEqual(self.project.images.count(),3)

    def test_invalid_replacement_and_upload_failure_keep_old(self):
        from unittest.mock import patch
        old=self.images[0].image.name
        data=self.payload();data['images-0-image']=SimpleUploadedFile('bad.png',b'not an image',content_type='image/png')
        response=self.client.post(self.url,data)
        self.assertEqual(response.status_code,200)
        self.images[0].refresh_from_db();self.assertEqual(self.images[0].image.name,old)
        data=self.payload();data['images-0-image']=picture()
        with patch('port_app.models.thumbnail' if False else 'port_app.media.thumbnail',side_effect=OSError('storage offline')):
            response=self.client.post(self.url,data)
        self.assertContains(response,'Save failed')
        self.images[0].refresh_from_db();self.assertEqual(self.images[0].image.name,old)

    def test_shared_managed_file_is_never_cleaned(self):
        from .media import schedule_cleanup
        image=self.images[0]
        ProjectImage.objects.create(project=self.project,image=image.image.name)
        with self.captureOnCommitCallbacks(execute=True):
            image.delete()
        self.assertTrue(image.image.storage.exists(image.image.name))

    def test_storage_without_filesystem_paths(self):
        from django.core.files.storage import InMemoryStorage
        from unittest.mock import patch
        storage=InMemoryStorage()
        with patch.object(ProjectImage._meta.get_field('image'),'storage',storage), patch.object(ProjectImage._meta.get_field('thumbnail'),'storage',storage):
            image=ProjectImage.objects.create(project=self.project,image=picture('remote.png'))
            self.assertTrue(storage.exists(image.image.name))
            self.assertTrue(storage.exists(image.thumbnail.name))
            image.alt_text='Remote storage image';image.save()
            with self.captureOnCommitCallbacks(execute=True): image.delete()
            self.assertFalse(storage.exists(image.image.name))

    def test_size_dimensions_count_and_csrf(self):
        from .media import validate_screenshot
        from django.core.exceptions import ValidationError
        from django.test import Client
        from io import BytesIO
        file=SimpleUploadedFile('big.png',b'x'*(2*1024*1024+1))
        with self.assertRaises(ValidationError):validate_screenshot(file)
        buf=BytesIO();Image.new('RGB',(4,4)).save(buf,'PNG')
        with self.assertRaises(ValidationError):validate_screenshot(SimpleUploadedFile('tiny.png',buf.getvalue()))
        data=self.payload();data['images-TOTAL_FORMS']='61'
        self.assertEqual(self.client.post(self.url,data).status_code,200)
        client=Client(enforce_csrf_checks=True);client.force_login(self.owner)
        self.assertEqual(client.post(self.url,self.payload()).status_code,403)

    def test_empty_upload_row_never_creates_a_blank_record(self):
        data=self.payload();data['images-TOTAL_FORMS']='4';data['images-3-position']='3'
        response=self.client.post(self.url,data)
        self.assertEqual(response.status_code,302)
        self.assertEqual(self.project.images.count(),3)

    def test_cleanup_failure_is_logged_and_retryable(self):
        from unittest.mock import patch
        from .models import MediaCleanup
        from .media import schedule_cleanup,clean_task
        image=self.images[0];name=image.image.name
        # Delete the record outside the callback capture, then exercise the durable retry queue.
        image.delete()
        with patch.object(ProjectImage._meta.get_field('image').storage,'delete',side_effect=OSError('offline')):
            with self.assertLogs('port_app.media',level='ERROR'):
                with self.captureOnCommitCallbacks(execute=True):schedule_cleanup(name)
        task=MediaCleanup.objects.get(name=name)
        clean_task(task)
        self.assertFalse(MediaCleanup.objects.filter(name=name).exists())
        self.assertFalse(image.image.storage.exists(name))

    def test_admin_inline_removal_and_standalone_path(self):
        from django.contrib.auth.models import Permission
        self.owner.is_staff=True;self.owner.save()
        self.owner.user_permissions.add(*Permission.objects.filter(codename__in=['view_project','change_project','view_projectimage','change_projectimage','delete_projectimage','add_projectimage']))
        url=reverse('admin:port_app_project_change',args=[self.project.pk])
        self.assertEqual(self.client.get(url).status_code,200)
        self.assertEqual(self.client.get(reverse('admin:port_app_projectimage_change',args=[self.images[0].pk])).status_code,200)
        data=self.payload();data.update({'title':self.project.title,'description':self.project.description,'start_year':'2024-01-01','done_year':'2024-02-01','in_type':'Django','user':str(self.owner.pk),'images-1-DELETE':'on','_save':'Save'})
        response=self.client.post(url,data)
        self.assertEqual(response.status_code,302)
        self.assertEqual(self.project.images.count(),2)
        self.project.refresh_from_db();self.assertEqual(self.project.description,'Keep description')

    def test_admin_other_owner_cannot_access_individual_image(self):
        from django.contrib.auth.models import Permission
        other=User.objects.create_user(username='staff-other',is_staff=True)
        other.user_permissions.add(*Permission.objects.filter(codename__in=['view_projectimage','change_projectimage','delete_projectimage']))
        self.client.force_login(other)
        url=reverse('admin:port_app_projectimage_change',args=[self.images[0].pk])
        self.assertRedirects(self.client.get(url),reverse('admin:index'),fetch_redirect_response=False)
        self.assertRedirects(self.client.post(url,{'caption':'unauthorized'}),reverse('admin:index'),fetch_redirect_response=False)
        self.images[0].refresh_from_db();self.assertNotEqual(self.images[0].caption,'unauthorized')
