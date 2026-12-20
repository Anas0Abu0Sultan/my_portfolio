"""Build optional, local image previews without changing uploaded media."""
import hashlib
import json
from pathlib import Path

from django.core.management.base import BaseCommand
from PIL import Image, ImageOps

from port_app.models import Personal, Project, ProjectImage


class Command(BaseCommand):
    help = 'Create responsive WebP previews; original uploaded media is preserved.'

    def handle(self, *args, **options):
        root = Path(__file__).resolve().parents[2] / 'static'
        target = root / 'img' / 'previews'
        target.mkdir(parents=True, exist_ok=True)
        fields = [item.image for item in Personal.objects.all()]
        fields += [item.cover_image for item in Project.objects.all()]
        fields += [item.image for item in ProjectImage.objects.all()]
        manifest = {}
        original_bytes = preview_bytes = 0
        for field in fields:
            if not field or field.name in manifest:
                continue
            try:
                path = Path(field.path)
                digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
                stat = path.stat()
                with Image.open(path) as source:
                    source = ImageOps.exif_transpose(source).convert('RGB')
                    variants = []
                    for width in sorted({min(size, source.width) for size in (480, 960, 1440)}):
                        preview = source.copy()
                        preview.thumbnail((width, 10000), Image.Resampling.LANCZOS)
                        name = f'img/previews/{digest}-{width}.webp'
                        preview.save(root / name, 'WEBP', quality=82, method=5)
                        variants.append({'width': preview.width, 'height': preview.height, 'path': name})
                    manifest[field.name] = {'mtime_ns': stat.st_mtime_ns, 'variants': variants}
                    original_bytes += stat.st_size
                    preview_bytes += (root / variants[0]['path']).stat().st_size
            except (OSError, ValueError, NotImplementedError) as exc:
                self.stderr.write(f'Skipped {field.name}: {exc}')
        (target / 'manifest.json').write_text(json.dumps(manifest, indent=2))
        self.stdout.write(self.style.SUCCESS(f'{len(manifest)} images prepared. Originals: {original_bytes:,} bytes; small previews: {preview_bytes:,} bytes.'))
