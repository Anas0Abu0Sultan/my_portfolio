"""Freeze only identity already shown publicly; never publish draft text or alter state."""
from django.db import migrations


def freeze_identity(apps,schema_editor):
    Page=apps.get_model('port_app','AcademicPage')
    Personal=apps.get_model('port_app','Personal')
    import json,re
    from pathlib import Path
    catalog_path=Path(__file__).resolve().parents[1]/'content'/'verified_profile.json'
    catalog=json.loads(catalog_path.read_text()) if catalog_path.exists() else {}
    normalize=lambda name:re.sub(r'[\W_]+','',name.casefold())
    for page in Page.objects.exclude(snapshot={}).iterator():
        personal=Personal.objects.filter(user_id=page.owner_id).first()
        if personal and 'profile' not in page.snapshot:
            snapshot=dict(page.snapshot)
            snapshot['profile']={'name':personal.name,'email':personal.email,'portrait':str(personal.image or '')}
            snapshot['social_links']=catalog.get('social_links',[]) if normalize(personal.name)==normalize(catalog.get('profile_name','')) else []
            Page.objects.filter(pk=page.pk).update(snapshot=snapshot)


class Migration(migrations.Migration):
    dependencies=[('port_app','0026_academicasset_transfer_key')]
    operations=[migrations.RunPython(freeze_identity,migrations.RunPython.noop)]
