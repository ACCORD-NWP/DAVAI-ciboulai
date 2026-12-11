from django.conf import settings


def url_prefix(request):
    """Expose the site mount path (settings.URL_PREFIX) to all templates."""
    return {'url_prefix': settings.URL_PREFIX}
