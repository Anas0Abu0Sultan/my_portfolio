"""Isolated local review settings; never uses the working portfolio database or SMTP."""
import os
from pathlib import Path
from .settings import *
REVIEW_ROOT = Path(os.environ.get('PORTFOLIO_REVIEW_ROOT', '/tmp/portfolio-academic-review'))
REVIEW_ROOT.mkdir(parents=True, exist_ok=True)
DATABASES = {'default': {'ENGINE':'django.db.backends.sqlite3','NAME': REVIEW_ROOT / 'review.sqlite3'}}
MEDIA_ROOT = REVIEW_ROOT / 'media'
STATIC_ROOT = REVIEW_ROOT / 'static'
EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
ALLOWED_HOSTS = ['localhost','127.0.0.1','testserver']
STORAGES = {'default': {'BACKEND':'django.core.files.storage.FileSystemStorage'}, 'staticfiles': {'BACKEND':'django.contrib.staticfiles.storage.StaticFilesStorage'}, 'academic_private': {'BACKEND':'django.core.files.storage.FileSystemStorage','OPTIONS':{'location':REVIEW_ROOT/'private_academic'}}}
