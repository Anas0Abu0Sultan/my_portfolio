from django.core.management.base import BaseCommand
from port_app.models import MediaCleanup
from port_app.media import clean_task


class Command(BaseCommand):
    help = 'Retry reference-aware cleanup of managed screenshot files.'

    def handle(self, **options):
        for task in MediaCleanup.objects.all().iterator():
            clean_task(task)
