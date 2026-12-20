from .models import Personal


def portfolio_identity(request):
    """Keep identity and CV consistent on public, form and auth pages."""
    return {'site_profile': Personal.objects.filter(user_id=2).first()}
