"""Cached first-page derivatives of manually reviewed PDFs, in private storage."""
import logging
import math
from contextlib import closing
from io import BytesIO
from threading import Lock

from django.core.files.base import ContentFile
from django.db import transaction

from .academic_storage import evidence_key
from .media import available_file, schedule_academic_cleanup
from .models import AcademicAsset

logger = logging.getLogger(__name__)
# PDFium must not be called concurrently by WSGI threads, even for separate PDFs.
_pdfium_lock = Lock()


def is_pdf(asset):
    return asset.kind not in ('image', 'portrait') and (
        asset.content_type == 'application/pdf' or (asset.file.name or '').lower().endswith('.pdf')
    )


def first_page_webp(field):
    with field.storage.open(field.name, 'rb') as source:
        payload = source.read(10 * 1024 * 1024 + 1)
    if len(payload) > 10 * 1024 * 1024 or not payload.startswith(b'%PDF-'):
        raise ValueError('Preview requires a PDF of at most 10 MB.')
    with _pdfium_lock:
        import pypdfium2 as pdfium
        with pdfium.PdfDocument(payload) as document:
            with closing(document[0]) as page:
                width, height = page.get_size()
                if not all(math.isfinite(n) and n > 0 for n in (width, height)):
                    raise ValueError('Invalid PDF page dimensions.')
                # Bound the raster before allocation, including unusually large pages.
                scale = min(720 / width, 1000 / height)
                with closing(page.render(scale=scale, limit_image_cache=True)) as bitmap:
                    with bitmap.to_pil() as rendered:
                        with rendered.convert('RGB') as image:
                            output = BytesIO()
                            image.save(output, 'WEBP', quality=80, method=4)
    return ContentFile(output.getvalue())


def generate_pdf_preview(asset_id, using='default'):
    """Idempotent upload/backfill hook. Never invoked by public page requests."""
    assets = AcademicAsset.objects.using(using)
    asset = assets.filter(pk=asset_id, approved=True).first()
    if asset is None or not is_pdf(asset):
        return 'skipped'
    old_name = asset.thumbnail.name
    requested = name = None
    try:
        if available_file(asset.thumbnail):
            return 'cached'
        derivative = first_page_webp(asset.file)
        requested = evidence_key(asset, 'pdf-preview.webp')
        name = asset.thumbnail.storage.save(requested, derivative)
        with transaction.atomic(using=using):
            # Do not overwrite a concurrent preview, replacement or revocation.
            changed = assets.filter(pk=asset.pk, approved=True, file=asset.file.name,
                                    thumbnail=old_name).update(thumbnail=name)
            schedule_academic_cleanup(old_name if changed else name, 'academic_thumbnail')
        return 'generated' if changed else 'skipped'
    except Exception:
        logger.exception('PDF preview failed for academic asset %s; retry generate_academic_previews.', asset_id)
        for key in {requested, name} - {None}:
            schedule_academic_cleanup(key, 'academic_thumbnail')
        return 'failed'
