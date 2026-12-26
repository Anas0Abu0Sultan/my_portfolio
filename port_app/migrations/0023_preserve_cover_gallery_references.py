from django.db import migrations


def preserve_covers(apps, schema_editor):
    Project=apps.get_model('port_app','Project')
    Image=apps.get_model('port_app','ProjectImage')
    for project in Project.objects.exclude(cover_image='').exclude(cover_image__isnull=True).iterator():
        images=list(Image.objects.filter(project_id=project.pk).order_by('pk'))
        cover=next((image for image in images if image.image==project.cover_image),None)
        if cover is None:
            cover=Image.objects.create(project_id=project.pk,image=project.cover_image,position=0,is_cover=True)
            images.insert(0,cover)
        for index,image in enumerate(images):
            Image.objects.filter(pk=image.pk).update(position=index,is_cover=image.pk==cover.pk)


class Migration(migrations.Migration):
    dependencies=[('port_app','0022_alter_project_cover_image')]
    # Reverse keeps the extra file references, which are valid in the legacy schema.
    # It must never remove media or discard any gallery edits made after upgrade.
    operations=[migrations.RunPython(preserve_covers,migrations.RunPython.noop)]
