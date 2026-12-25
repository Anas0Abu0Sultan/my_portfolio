from django.core.management.base import BaseCommand, CommandError
from port_app.models import Personal
from port_app.academic import setup_page


class Command(BaseCommand):
    help = 'Create missing academic draft once. Never publishes or overwrites existing edits.'

    def handle(self, **options):
        from port_app.ownership import public_personal
        personal=public_personal()
        if not personal:raise CommandError('The existing routed portfolio profile was not found.')
        page=setup_page(personal.user)
        self.stdout.write(f'Academic draft {page.pk}: {page.entries.count()} items; publication unchanged.')
