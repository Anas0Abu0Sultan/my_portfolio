from io import BytesIO, StringIO
from unittest.mock import patch

from PIL import Image, ImageDraw
from django.contrib.auth.models import Permission, User
from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command, CommandError
from django.db import transaction
from django.test import TestCase, override_settings
from django.urls import reverse

from . import test_redesign as fixtures
from .academic import publish
from .academic_previews import generate_pdf_preview, trim_blank_margins
from .models import AcademicAsset


def pdf_file(name='reviewed.pdf'):
    output = BytesIO()
    with Image.new('RGB', (300, 420), 'teal') as first, Image.new('RGB', (300, 420), 'red') as second:
        first.save(output, 'PDF', save_all=True, append_images=[second])
    return SimpleUploadedFile(name, output.getvalue(), content_type='application/pdf')


class PrivateObjectStorage(Storage):
    """No filesystem path or public URL, like a private remote bucket."""
    def __init__(self):
        self.files = {}

    def _open(self, name, mode='rb'):
        return ContentFile(self.files[name], name=name)

    def _save(self, name, content):
        self.files[name] = content.read()
        return name

    def exists(self, name):
        return name in self.files

    def delete(self, name):
        self.files.pop(name, None)


@override_settings(ALLOWED_HOSTS=['testserver'])
class AcademicPreviewTests(TestCase):
    setUp = fixtures.RedesignTests.setUp
    approved_image = fixtures.RedesignTests.approved_image

    def document(self, generate=True, **kwargs):
        with self.captureOnCommitCallbacks(execute=generate):
            asset = AcademicAsset.objects.create(page=self.page, label='LOCAL TEST PDF', kind='document',
                                                file=pdf_file(), content_type='application/pdf', **kwargs)
        asset.refresh_from_db()
        return asset

    def test_future_dashboard_upload_renders_only_first_page_as_bounded_webp(self):
        self.owner.user_permissions.add(Permission.objects.get(codename='publish_public_evidence'))
        original = pdf_file()
        payload = original.read(); original.seek(0)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(reverse('academic_asset_add'), {
                'label': 'LOCAL REVIEWED TEST', 'kind': 'document', 'file': original, 'reviewed': 'on'})
        self.assertEqual(response.status_code, 302)
        asset = self.page.assets.get()
        with asset.thumbnail.storage.open(asset.thumbnail.name, 'rb') as stream, Image.open(stream) as image:
            self.assertEqual(image.format, 'WEBP')
            self.assertLessEqual(image.width, 720); self.assertLessEqual(image.height, 1000)
            red, green, blue = image.getpixel((image.width // 2, image.height // 2))
            self.assertLess(red, 20); self.assertGreater(green, 100); self.assertGreater(blue, 100)
        with asset.file.storage.open(asset.file.name, 'rb') as stream:
            self.assertEqual(stream.read(), payload)

    def test_existing_pdfs_backfill_without_reupload_and_cached_rerun(self):
        asset = self.document(generate=False, approved=True)
        out = StringIO()
        call_command('generate_academic_previews', stdout=out)
        self.assertIn('Generated: 1', out.getvalue())
        asset.refresh_from_db(); name = asset.thumbnail.name
        self.assertTrue(name)
        with patch('port_app.academic_previews.first_page_webp') as render:
            call_command('generate_academic_previews', stdout=StringIO())
            render.assert_not_called()
        asset.refresh_from_db(); self.assertEqual(asset.thumbnail.name, name)
        self.assertEqual(self.page.assets.count(), 1)
        asset.thumbnail.storage.delete(name)
        call_command('generate_academic_previews', asset_id=asset.pk, stdout=StringIO())
        asset.refresh_from_db(); self.assertNotEqual(asset.thumbnail.name, name)
        self.assertTrue(asset.thumbnail.storage.exists(asset.thumbnail.name))

    def test_force_regenerates_cache_preserves_original_and_manual_cover(self):
        asset = self.document(approved=True)
        cover = self.approved_image()
        entry = self.page.entries.get(key='degree'); entry.asset = asset; entry.document_cover = cover; entry.save()
        old_thumbnail = asset.thumbnail.name
        with asset.file.storage.open(asset.file.name, 'rb') as source:
            original = source.read()
        with self.captureOnCommitCallbacks(execute=True):
            call_command('generate_academic_previews', force=True, stdout=StringIO())
        asset.refresh_from_db(); entry.refresh_from_db()
        self.assertNotEqual(asset.thumbnail.name, old_thumbnail)
        self.assertFalse(asset.thumbnail.storage.exists(old_thumbnail))
        self.assertEqual(entry.document_cover_id, cover.pk)
        with asset.file.storage.open(asset.file.name, 'rb') as source:
            self.assertEqual(source.read(), original)
        cached = asset.thumbnail.name
        with patch('port_app.academic_previews.first_page_webp', side_effect=ValueError('Cannot render')), \
             self.assertLogs('port_app.academic_previews', level='ERROR'):
            self.assertEqual(generate_pdf_preview(asset.pk, force=True), 'failed')
        asset.refresh_from_db(); self.assertEqual(asset.thumbnail.name, cached)
        self.assertTrue(asset.thumbnail.storage.exists(cached))

    def test_margin_trim_preserves_all_marks_including_faint_edge_content(self):
        with Image.new('RGB', (400, 600), 'white') as page:
            ImageDraw.Draw(page).rectangle((100, 120, 300, 360), fill='black')
            with trim_blank_margins(page) as preview:
                self.assertLess(preview.width, page.width)
                self.assertLess(preview.height, page.height)
                self.assertEqual(dict((color, count) for count, color in page.getcolors())[(0, 0, 0)],
                                 dict((color, count) for count, color in preview.getcolors())[(0, 0, 0)])
            page.putpixel((1, 1), (254, 254, 254))
            page.putpixel((398, 598), (254, 254, 254))
            with trim_blank_margins(page) as preview:
                self.assertEqual(preview.size, page.size)
        for color in ('white', (254, 254, 254)):
            with Image.new('RGB', (400, 600), color) as page, trim_blank_margins(page) as preview:
                self.assertEqual(preview.size, page.size)

    def test_replacement_generates_preview_without_changing_published_copy_or_cover(self):
        old = self.document(approved=True)
        cover = self.approved_image()
        entry = self.page.entries.get(key='degree'); entry.asset = old; entry.document_cover = cover; entry.save()
        publish(self.page, self.personal, self.owner)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(reverse('academic_asset_edit', args=[old.pk]), {
                'label': 'Replacement test PDF', 'kind': 'document', 'file': pdf_file('replacement.pdf'), 'reviewed': 'on'})
        self.assertEqual(response.status_code, 302)
        entry.refresh_from_db(); replacement = entry.asset
        self.assertNotEqual(replacement.pk, old.pk)
        self.assertNotEqual(replacement.file.name, old.file.name)
        self.assertTrue(replacement.thumbnail); self.assertEqual(entry.document_cover_id, cover.pk)
        self.assertTrue(old.thumbnail.storage.exists(old.thumbnail.name))
        self.client.logout()
        self.assertContains(self.client.get(reverse('academic_support')), reverse('academic_asset', args=[old.pk]))
        self.assertEqual(self.client.get(reverse('academic_asset', args=[replacement.pk]) + '?variant=thumbnail').status_code, 404)

    def test_manual_cover_priority_and_publication_revocation_privacy(self):
        asset = self.document(approved=True)
        cover = self.approved_image()
        entry = self.page.entries.get(key='degree'); entry.asset = asset; entry.document_cover = cover; entry.save()
        url = reverse('academic_asset', args=[asset.pk])
        self.client.logout()
        self.assertEqual(self.client.get(url + '?variant=thumbnail').status_code, 404)
        self.client.force_login(User.objects.create_user(username='staff-viewer', is_staff=True))
        self.assertEqual(self.client.get(url + '?variant=thumbnail').status_code, 404)
        publish(self.page, self.personal, self.owner)
        self.client.logout()
        for route in ('academic_support', 'academic_support_ar'):
            response = self.client.get(reverse(route))
            item = next(e for e in response.context['groups']['evidence'] if e['id'] == entry.pk)
            self.assertEqual(item['document_preview_url'], reverse('academic_asset', args=[cover.pk]) + '?variant=thumbnail')
            self.assertContains(response, 'data-pdf-preview')
            self.assertNotContains(response, asset.file.name); self.assertNotContains(response, asset.thumbnail.name)
        thumb = self.client.get(url + '?variant=thumbnail')
        self.assertEqual(thumb['Content-Type'], 'image/webp')
        self.assertIn('.webp', thumb['Content-Disposition']); thumb.close()
        for suffix, disposition in (('', 'attachment'), ('?view=1', 'inline')):
            response = self.client.get(url + suffix)
            self.assertEqual(response['Content-Type'], 'application/pdf')
            self.assertTrue(response['Content-Disposition'].startswith(disposition)); response.close()
        cover.approved = False; cover.save()
        response = self.client.get(reverse('academic_support'))
        item = next(e for e in response.context['groups']['evidence'] if e['id'] == entry.pk)
        self.assertEqual(item['document_preview_url'], url + '?variant=thumbnail')
        asset.approved = False; asset.save()
        for suffix in ('', '?view=1', '?variant=thumbnail'):
            self.assertEqual(self.client.get(url + suffix).status_code, 404)
        self.assertNotContains(self.client.get(reverse('academic_support')), url)

    def test_unapproved_drafts_never_generate_or_leak_and_unpublish_withdraws_preview(self):
        private = self.document(approved=False)
        call_command('generate_academic_previews', stdout=StringIO())
        private.refresh_from_db(); self.assertFalse(private.thumbnail)
        public = self.document(approved=True)
        entry = self.page.entries.get(key='degree'); entry.asset = public; entry.save()
        publish(self.page, self.personal, self.owner)
        self.page.published = False; self.page.save(update_fields=['published'])
        self.client.logout()
        self.assertEqual(self.client.get(reverse('academic_support')).status_code, 404)
        for asset in (private, public):
            self.assertEqual(self.client.get(reverse('academic_asset', args=[asset.pk]) + '?variant=thumbnail').status_code, 404)

    def test_requests_do_not_generate_and_missing_derivative_is_not_pdf_image(self):
        asset = self.document(generate=False, approved=True)
        entry = self.page.entries.get(key='degree'); entry.asset = asset; entry.save()
        publish(self.page, self.personal, self.owner)
        with patch('port_app.academic_previews.first_page_webp') as render:
            self.client.get(reverse('academic_preview'))
            self.client.logout()
            response = self.client.get(reverse('academic_support'))
            self.assertContains(response, 'data-pdf-preview')
            self.assertNotContains(response, 'class="document-cover"')
            self.assertEqual(self.client.get(reverse('academic_asset', args=[asset.pk]) + '?variant=thumbnail').status_code, 404)
            render.assert_not_called()

    def test_rolled_back_upload_never_runs_preview_hook(self):
        with patch('port_app.academic_previews.first_page_webp') as render:
            with self.captureOnCommitCallbacks(execute=True):
                with self.assertRaises(ValueError), transaction.atomic():
                    self.document(generate=False, approved=True)
                    raise ValueError('Abort upload')
            render.assert_not_called()

    def test_private_pathless_storage_and_failed_database_write_cleanup(self):
        storage = PrivateObjectStorage()
        with patch.object(AcademicAsset._meta.get_field('file'), 'storage', storage), \
             patch.object(AcademicAsset._meta.get_field('thumbnail'), 'storage', storage):
            asset = self.document(generate=False, approved=True)
            original = dict(storage.files)
            with self.assertLogs('port_app.academic_previews', level='ERROR'), \
                 patch('django.db.models.query.QuerySet.update', side_effect=RuntimeError('DB failure')), \
                 self.captureOnCommitCallbacks(execute=True):
                self.assertEqual(generate_pdf_preview(asset.pk), 'failed')
            self.assertEqual(storage.files, original)
            self.assertEqual(generate_pdf_preview(asset.pk), 'generated')
            asset.refresh_from_db()
            self.assertTrue(storage.exists(asset.thumbnail.name))

    def test_render_failure_reports_retry_without_changing_document(self):
        asset = self.document(generate=False, approved=True)
        original = asset.file.name
        with patch('port_app.academic_previews.first_page_webp', side_effect=ValueError('Invalid PDF')), \
             self.assertLogs('port_app.academic_previews', level='ERROR'), self.assertRaises(CommandError):
            call_command('generate_academic_previews', stdout=StringIO())
        asset.refresh_from_db()
        self.assertEqual(asset.file.name, original); self.assertFalse(asset.thumbnail)
        self.assertTrue(asset.approved); self.assertTrue(asset.file.storage.exists(original))

    def test_partial_storage_failure_cleans_only_new_derivative(self):
        asset = self.document(generate=False, approved=True)
        storage = asset.thumbnail.storage
        save = storage.save

        def partial_save(name, content):
            save(name, content)
            raise OSError('Upload interrupted after write')

        with patch.object(storage, 'save', side_effect=partial_save), \
             self.assertLogs('port_app.academic_previews', level='ERROR'), \
             self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(generate_pdf_preview(asset.pk), 'failed')
        asset.refresh_from_db(); self.assertFalse(asset.thumbnail)
        self.assertTrue(storage.exists(asset.file.name))
        self.assertEqual(len(list((self.root / 'private' / 'reviewed').iterdir())), 1)
