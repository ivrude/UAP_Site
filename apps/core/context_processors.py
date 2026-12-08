from django.utils.functional import SimpleLazyObject

from .models import SiteSettings


def site_settings(request):
    """``{{ site_settings }}`` in every template; queried only when used."""
    return {"site_settings": SimpleLazyObject(SiteSettings.load)}
