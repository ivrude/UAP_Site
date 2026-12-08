from django import template
from django.urls import translate_url
from django.utils.safestring import mark_safe

register = template.Library()


@register.simple_tag(takes_context=True)
def lang_url(context, lang_code):
    """URL of the current page in another language (query string kept)."""
    request = context["request"]
    url = translate_url(request.path, lang_code)
    query = request.GET.urlencode()
    return f"{url}?{query}" if query else url


@register.simple_tag(takes_context=True)
def nav_current(context, section):
    """``aria-current="page"`` for the main-menu item of the current section."""
    match = getattr(context.get("request"), "resolver_match", None)
    return mark_safe('aria-current="page"') if match and match.namespace == section else ""
