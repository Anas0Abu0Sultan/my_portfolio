"""One configured public profile; never derive authority from a numeric ID."""
from django.conf import settings
from django.shortcuts import get_object_or_404
from .models import Personal


def public_personal():
    qs=Personal.objects.select_related('user')
    username=getattr(settings,'PORTFOLIO_OWNER_USERNAME','')
    return qs.filter(user__username=username).first() if username else qs.order_by('pk').first()


def require_owner(request):
    personal=public_personal()
    if personal is None or not request.user.is_authenticated or request.user.pk!=personal.user_id:
        from django.http import Http404
        raise Http404
    return personal
