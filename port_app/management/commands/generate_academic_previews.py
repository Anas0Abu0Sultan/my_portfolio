from collections import Counter

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Q

from port_app.academic_previews import generate_pdf_preview
from port_app.models import AcademicAsset


class Command(BaseCommand):
    help = 'Cache missing first-page WebP previews of reviewed academic PDFs in protected storage.'

    def add_arguments(self, parser):
        parser.add_argument('--asset-id', type=int, help='Retry one reviewed copy only.')
        parser.add_argument('--force', action='store_true', help='Regenerate cached PDF previews; originals and manual covers are retained.')

    def handle(self, *args, **options):
        try:
            import pypdfium2  # noqa: F401
        except ImportError as exc:
            raise CommandError('Install pypdfium2 from requirements.txt first.') from exc
        assets = AcademicAsset.objects.filter(approved=True).exclude(kind__in=('image', 'portrait')).filter(
            Q(content_type='application/pdf') | Q(file__iendswith='.pdf'))
        if options['asset_id'] is not None:
            assets = assets.filter(pk=options['asset_id'])
        counts = Counter(generate_pdf_preview(pk, force=options['force']) for pk in assets.values_list('pk', flat=True).iterator())
        self.stdout.write('Generated: {generated}; cached: {cached}; skipped: {skipped}; failed: {failed}.'.format(
            **{key: counts[key] for key in ('generated', 'cached', 'skipped', 'failed')}))
        if counts['failed']:
            raise CommandError('Some previews failed; PDFs are unchanged. Check the logs, then rerun this command.')
