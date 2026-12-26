from django import template

register=template.Library()


@register.filter
def language_fields(form, language):
    return [field for field in form.visible_fields() if field.name.endswith('_'+language)]


@register.filter
def shared_fields(form):
    return [field for field in form.visible_fields() if not field.name.endswith(('_en','_ar'))]
