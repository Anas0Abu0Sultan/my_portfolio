import uuid
from django.db import migrations, models


def assign_keys(apps,schema_editor):
    Asset=apps.get_model('port_app','AcademicAsset')
    for asset in Asset.objects.filter(transfer_key__isnull=True).iterator():
        Asset.objects.filter(pk=asset.pk).update(transfer_key=uuid.uuid4())


class Migration(migrations.Migration):
    dependencies=[('port_app','0025_alter_academicentry_asset')]
    operations=[
        migrations.AddField(model_name='academicasset',name='transfer_key',field=models.UUIDField(null=True,editable=False)),
        migrations.RunPython(assign_keys,migrations.RunPython.noop),
        migrations.AlterField(model_name='academicasset',name='transfer_key',field=models.UUIDField(default=uuid.uuid4,editable=False,unique=True)),
    ]
