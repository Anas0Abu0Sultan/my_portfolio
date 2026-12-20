"""Read-only presentation of existing portfolio records and sourced new metadata.

No network requests, model saves or database imports occur in this layer.
The JSON catalog covers fields absent from the legacy schema; ORM content
continues to supply identity, projects, roles, education, skills and contact.
"""
import json
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from .models import Education, Experience, Project, Service, Skill


def safe_external_url(value):
    try:
        parsed = urlsplit(value or '')
        if parsed.scheme in ('https', 'http') and parsed.hostname and not parsed.username and not parsed.password:
            return value
    except ValueError:
        pass
    return ''


@lru_cache(maxsize=1)
def evidence_catalog():
    return json.loads((Path(__file__).parent / 'content' / 'verified_profile.json').read_text())


def profile_evidence(personal):
    catalog = evidence_catalog()
    def normalize(value):
        return re.sub(r'[\W_]+', '', value.casefold())
    if normalize(personal.name) != normalize(catalog['profile_name']):
        return {}
    return catalog


def split_experiences(experiences):
    professional, research = [], []
    for experience in experiences:
        role = f'{experience.title} {experience.position}'.casefold()
        (research if re.search(r'\bresearch(?:er)?\b|\bneural\b', role) else professional).append(experience)
    return professional, research


def group_skills(skills):
    patterns = [
        ('Backend engineering', r'python|django|rest|\bapi\b|php|java(?!script)'),
        ('Databases', r'sql|mongo|redis|database'),
        ('Infrastructure', r'docker|nginx|\bgit\b|ci.?cd|linux|cloud'),
        ('Frontend', r'html|css|javascript|\bjs\b|react|vue'),
        ('AI & data science', r'machine|neural|data analysis|tensorflow|pytorch'),
    ]
    groups = {name: [] for name, _ in patterns}
    groups['Other technologies'] = []
    for skill in skills:
        name = next((name for name, pattern in patterns if re.search(pattern, skill.name, re.I)), 'Other technologies')
        groups[name].append(skill)
    return [{'name': name, 'skills': items} for name, items in groups.items() if items]


def clean_biography(text, name=''):
    # The user's graduation update supersedes the old student-status clause.
    # Keep all other editable biography text and never mutate the model.
    if name:
        text = re.sub(r'^[^.]*?\b(?:is\s+)?a\s+[^.]*?\bstudent\s+at\s+[^.]*?\band\s+a\s+(?:skilled\s+)?', 'I am a ', text, count=1, flags=re.I)
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    stale = re.compile(r'currently\s+(?:pursuing|in the final)|credit hours (?:left|to)|hours left|\bundergraduate student\b', re.I)
    return ' '.join(sentence for sentence in sentences if not stale.search(sentence))


def paragraphs(text):
    return [re.sub(r'\s+', ' ', item).strip(' •\t\n') for item in re.split(r'\n\s*\n|\n(?=[•●])', text.replace('\r\n', '\n')) if item.strip()]


def technology_tags(project):
    text = f'{project.in_type} {project.description}'
    candidates = [('Python', r'\bpython\b'), ('Django', r'\bdjango\b'), ('HTML', r'\bhtml\b'), ('CSS', r'\bcss\b'), ('JavaScript', r'\bjavascript\b|\bjs\b'), ('PostgreSQL', r'\bpostgresql\b'), ('REST API', r'\brest\b')]
    tags = [label for label, pattern in candidates if re.search(pattern, text, re.I)]
    if project.in_type and project.in_type not in tags:
        tags.insert(0, project.in_type)
    return tags


def decorate_project(project):
    project.technology_tags = technology_tags(project)
    project.description_paragraphs = paragraphs(project.description)
    # Physical line wrapping in old descriptions is not a paragraph boundary.
    summary = re.sub(r'\s+', ' ', project.description).strip()
    summary = re.sub(r'^' + re.escape(project.title) + r'\s*[:,]?\s*', '', summary, flags=re.I)
    summary = re.sub(r'^(?:backend\s*django\s*,?\s*(?:with\s+)?front\s*end\s*:?\s*html\s*,\s*css\s*(?:and\s+)?javascript[.,]?\s*)', '', summary, flags=re.I)
    summary = re.sub(r'([.,])(?=[A-Za-z])', r'\1 ', summary)
    summary = re.sub(r'Helped (?:the )?customers to', 'Enables customers to', summary, flags=re.I)
    summary = re.sub(r'^Help them', 'Helps customers', summary, flags=re.I)
    summary = re.sub(r'buy products and Purchase products', 'purchase products', summary, flags=re.I)
    project.summary = summary[:1].upper() + summary[1:]
    features = [
        ('Shopping cart', r'shopping cart'),
        ('Card payments', r'electronic cards'),
        ('CV uploads', r'upload.{0,40}CV'),
        ('Job applications', r'job applications|applications for the job'),
        ('WhatsApp ordering', r'order.{0,30}WhatsApp'),
    ]
    project.feature_points = [label for label, pattern in features if re.search(pattern, project.description, re.I | re.S)]
    return project


def build_portfolio_context(personal):
    skills = list(Skill.objects.filter(user_id=personal.user_id))
    educations = list(Education.objects.filter(user_id=personal.user_id).order_by('-graduated_year'))
    professional, research = split_experiences(Experience.objects.filter(user_id=personal.user_id))
    evidence = profile_evidence(personal)
    publications = []
    for entry in research:
        entry.public_link = safe_external_url(entry.link)
        searchable = f'{entry.title} {entry.description}'.casefold()
        publication = next((item for item in evidence.get('publications', []) if all(term in searchable for term in item['match_terms'])), None)
        if publication:
            publications.append(dict(publication, record=entry))
        else:
            entry.description_paragraphs = paragraphs(entry.description)
    for entry in professional:
        entry.description_paragraphs = paragraphs(entry.description)
        entry.public_link = safe_external_url(entry.link)
    for education in educations:
        education.public_description = clean_biography(education.description or '')
    degree = educations[0] if educations else None
    research_text = ' '.join(f'{entry.title} {entry.description}' for entry in research)
    research_topics = ['Neural networks', 'Machine learning'] if re.search(r'neural', research_text, re.I) else []
    base_title = personal.title.split('|')[0].strip()
    headline = f'{base_title} | Backend Developer' if 'django' in personal.title.casefold() else personal.title
    if research and 'research' not in headline.casefold():
        headline += ' & AI Researcher'
    return {
        'personal_info': personal,
        'headline': headline,
        'biography': clean_biography(personal.description, personal.name),
        'primary_education': degree,
        'skills': skills,
        'skill_groups': group_skills(skills),
        'research_topics': research_topics,
        'educations': educations,
        'experiences': professional,
        'research_entries': research,
        'publications': publications,
        'unmatched_research': [entry for entry in research if not any(pub['record'].pk == entry.pk for pub in publications)],
        'projects': [decorate_project(project) for project in Project.objects.filter(user_id=personal.user_id)],
        'services': Service.objects.filter(user_id=personal.user_id).prefetch_related('can_do_items'),
        'evidence': evidence,
        'is_owner': False,
    }
