"""Private-by-default evidence storage. Never mounted under MEDIA_URL."""
from uuid import uuid4
from pathlib import Path
from django.conf import settings
from django.core.files.storage import FileSystemStorage, storages


def evidence_storage():
    if 'academic_private' in settings.STORAGES:
        return storages['academic_private']
    return FileSystemStorage(location=Path(settings.BASE_DIR) / 'private_academic', base_url=None)


def evidence_key(instance, filename):
    return f'reviewed/{uuid4().hex}{Path(filename).suffix.lower()}'
