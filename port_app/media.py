"""Storage-neutral media validation, unique writes and reference-aware cleanup."""
import logging
from io import BytesIO
from uuid import uuid4
from pathlib import PurePosixPath
from PIL import Image, ImageOps, UnidentifiedImageError
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import transaction

logger = logging.getLogger(__name__)


def unique_image_key(instance, filename):
    return f'images/projects_images/managed/{uuid4().hex}{PurePosixPath(filename).suffix.lower()}'


def validate_screenshot(value):
    if not value:
        return
    if value.size > 2 * 1024 * 1024:
        raise ValidationError('Maximum size is 2 MB per image. Choose a smaller file.')
    try:
        value.seek(0)
        with Image.open(value) as image:
            if image.format not in ('JPEG', 'PNG', 'WEBP', 'GIF'):
                raise ValidationError('Use a decoded JPEG, PNG, WebP or GIF image.')
            if min(image.size) < 16 or max(image.size) > 12000 or image.width * image.height > 40000000:
                raise ValidationError('Images must be at least 16 × 16, at most 12000 pixels per side and 40 megapixels.')
            image.verify()
    except (OSError, ValueError, UnidentifiedImageError, Image.DecompressionBombError) as exc:
        raise ValidationError('This image could not be decoded. Choose a valid image.') from exc
    finally:
        value.seek(0)


def thumbnail(field):
    with field.storage.open(field.name, 'rb') as source:
        with Image.open(source) as image:
            image = ImageOps.exif_transpose(image).convert('RGB')
            image.thumbnail((640, 480))
            output = BytesIO()
            image.save(output, 'WEBP', quality=82)
    return ContentFile(output.getvalue())


def schedule_cleanup(name, field='image'):
    if not name or not name.startswith('images/projects_images/') or '..' in name.split('/'):
        # Only application-owned screenshot keys are eligible, never fallback assets.
        return
    from .models import MediaCleanup
    def enqueue():
        task, _ = MediaCleanup.objects.get_or_create(name=name, field=field)
        clean_task(task)
    transaction.on_commit(enqueue, robust=True)


def clean_task(task):
    if task.field in ('academic_file','academic_thumbnail'):
        from .models import AcademicAsset
        from django.db.models import Q
        if AcademicAsset.objects.filter(Q(file=task.name)|Q(thumbnail=task.name)).exists():
            task.delete();return
        try:AcademicAsset._meta.get_field('thumbnail' if task.field=='academic_thumbnail' else 'file').storage.delete(task.name)
        except Exception:logger.exception('Private copy cleanup failed; retry cleanup_portfolio_media.')
        else:task.delete()
        return
    from .models import ProjectImage, Project, Personal
    from django.db.models import Q
    if ProjectImage.objects.filter(Q(image=task.name) | Q(thumbnail=task.name)).exists() or Project.objects.filter(cover_image=task.name).exists() or Personal.objects.filter(image=task.name).exists():
        task.delete()
        return
    try:
        ProjectImage._meta.get_field(task.field).storage.delete(task.name)
    except Exception:
        logger.exception('Media cleanup failed; retry with cleanup_portfolio_media: %s', task.name)
    else:
        task.delete()


def available_file(field):
    if not field:
        return False
    try:
        return field.storage.exists(field.name)
    except (OSError, NotImplementedError):
        logger.warning('Media availability check failed; using the text fallback.')
        return False


def schedule_academic_cleanup(name,field='academic_file'):
    if not name or not name.startswith('reviewed/') or '..' in name.split('/'):return
    from .models import MediaCleanup
    def enqueue():
        task,_=MediaCleanup.objects.get_or_create(name=name,field=field)
        clean_task(task)
    transaction.on_commit(enqueue,robust=True)
