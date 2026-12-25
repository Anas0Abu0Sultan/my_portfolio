from django import template
register = template.Library()

@register.inclusion_tag('academic/prose.html')
def academic_prose(text, more='Read more'):
    words=(text or '').split()
    cut=max(24,round(len(words)*.60)) if len(words)>45 else len(words)
    return {'excerpt':' '.join(words[:cut]), 'remaining':' '.join(words[cut:]), 'more':more}
