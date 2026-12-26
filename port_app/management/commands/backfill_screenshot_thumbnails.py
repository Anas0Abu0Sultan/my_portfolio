from django.core.management.base import BaseCommand
from port_app.models import ProjectImage
from port_app.media import thumbnail, schedule_cleanup


class Command(BaseCommand):
    help = 'Generate separate thumbnails for historical screenshots without changing originals.'

    def handle(self, **options):
        for image in ProjectImage.objects.filter(thumbnail='').exclude(image='').iterator():
            try:
                image.thumbnail.save('thumbnail.webp',thumbnail(image.image),save=False)
                ProjectImage.objects.filter(pk=image.pk,thumbnail='').update(thumbnail=image.thumbnail.name)
            except Exception as exc:
                if image.thumbnail: schedule_cleanup(image.thumbnail.name,'thumbnail')
                self.stderr.write(f'Screenshot {image.pk}: {type(exc).__name__}; original retained. Retry this command.')
