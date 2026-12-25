"""Create a disposable local review copy. Never connect to or modify production.

Run from the repository root:
  PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 .venv/bin/python docs/academic-support/prepare_review.py
"""
import os
import shutil
import sqlite3
from pathlib import Path

root=Path(os.environ.get('PORTFOLIO_REVIEW_ROOT','/tmp/portfolio-academic-review'))
if (root/'review.sqlite3').exists():
    raise SystemExit('Review database already exists. Choose a fresh PORTFOLIO_REVIEW_ROOT instead of overwriting it.')
root.mkdir(parents=True,exist_ok=True)
source=sqlite3.connect('file:db.sqlite3?mode=ro',uri=True)
target=sqlite3.connect(root/'review.sqlite3')
source.backup(target)
source.close();target.close()
shutil.copytree('media',root/'media',dirs_exist_ok=True)
os.environ['PORTFOLIO_REVIEW_ROOT']=str(root)
os.environ['DJANGO_SETTINGS_MODULE']='portfolio.local_review_settings'
import django
django.setup()
from datetime import date
from io import BytesIO
from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client
from port_app.academic import setup_page,publish
from port_app.models import Personal,Project,ProjectImage
call_command('migrate',verbosity=0)
personal=Personal.objects.select_related('user').get(user_id=2)
page=setup_page(personal.user)
publish(page,personal,personal.user)  # Disposable local published fixture only.
project=Project.objects.create(user=personal.user,title='LOCAL TEST · Screenshot editor',description='Safe local fixture. No patient or beneficiary data.',start_year=date(2024,1,1),done_year=date(2024,2,1))
for i,name in enumerate('ABC'):
    data=BytesIO();Image.new('RGB',(80,60),'navy').save(data,'PNG')
    ProjectImage.objects.create(project=project,image=SimpleUploadedFile(name+'.png',data.getvalue(),content_type='image/png'),caption='Local test image '+name,alt_text='Solid navy test image '+name,position=i,is_cover=i==0)
project.cover_image=project.images.first().image;project.save(update_fields=['cover_image'])
Image.new('RGB',(160,100),'#234b60').save(root/'safe.png')
client=Client();client.force_login(personal.user)
(root/'session.txt').write_text(client.cookies['sessionid'].value)
(root/'project_id.txt').write_text(str(project.pk))
print('Disposable review fixtures ready. All writes are under',root)
