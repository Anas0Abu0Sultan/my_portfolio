from .ownership import public_personal

def portfolio_identity(request):
    return {'site_profile': public_personal()}
