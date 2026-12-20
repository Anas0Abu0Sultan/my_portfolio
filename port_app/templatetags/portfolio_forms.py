from django import template

register = template.Library()


@register.filter
def accessible_field(field):
    """Connect Django 5.1 widgets to their visible help and validation text."""
    described_by = []
    if field.help_text:
        described_by.append(f'{field.auto_id}_helptext')
    if field.errors:
        described_by.append(f'{field.auto_id}_error')
    attrs = {'aria-describedby': ' '.join(described_by)} if described_by else {}
    return field.as_widget(attrs=attrs)
