from django.db import migrations


def preserve_primary_images(apps,schema_editor):
    Entry=apps.get_model('port_app','AcademicEntry')
    Image=apps.get_model('port_app','AcademicImage')
    for entry in Entry.objects.filter(kind='chapter',asset__kind='image').iterator():
        if not Image.objects.filter(entry_id=entry.pk).exists():
            Image.objects.create(entry_id=entry.pk,asset_id=entry.asset_id,position=0,caption_en=entry.subtitle_en,caption_ar=entry.subtitle_ar)


class Migration(migrations.Migration):
    dependencies=[('port_app','0027_freeze_existing_published_identity')]
    operations=[migrations.RunPython(preserve_primary_images,migrations.RunPython.noop)]
