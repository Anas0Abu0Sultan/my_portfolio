import json
from functools import lru_cache
from pathlib import Path

from django import template
from django.templatetags.static import static

register = template.Library()


@lru_cache(maxsize=1)
def preview_manifest():
    try:
        return json.loads((Path(__file__).resolve().parents[1] / 'static/img/previews/manifest.json').read_text())
    except (OSError, ValueError):
        return {}


@register.inclusion_tag('components/responsive_image.html')
def responsive_image(image, alt, css_class='', sizes='100vw', eager=False):
    if not image:
        return {}
    source = image.url
    variants = preview_manifest().get(image.name, {})
    try:
        if variants and Path(image.path).stat().st_mtime_ns != variants['mtime_ns']:
            variants = {}
    except (OSError, NotImplementedError):
        variants = {}
    entries = variants.get('variants', [])
    return {
        'src': static(entries[0]['path']) if entries else source,
        'srcset': ', '.join(f"{static(item['path'])} {item['width']}w" for item in entries),
        'sizes': sizes,
        'width': entries[0]['width'] if entries else 800,
        'height': entries[0]['height'] if entries else 600,
        'alt': alt,
        'css_class': css_class,
        'eager': eager,
    }
