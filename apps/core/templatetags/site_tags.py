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


@register.simple_tag
def picture(fieldfile, alt="", sizes="100vw", eager=False, css="media", kind="photo"):
    """<img> with WebP srcset renditions. ``eager`` for first-screen images; others are lazy."""
    from django.forms.utils import flatatt
    from django.utils.html import format_html

    from apps.core.images import LOGO_WIDTHS, PHOTO_WIDTHS, srcset

    if not fieldfile:
        return ""
    attrs = {"class": css or None, "src": fieldfile.url, "alt": alt}
    candidates = srcset(fieldfile, LOGO_WIDTHS if kind == "logo" else PHOTO_WIDTHS)
    if candidates:
        attrs["srcset"] = candidates
        attrs["sizes"] = sizes
    if eager:
        attrs["fetchpriority"] = "high"
    else:
        attrs["loading"] = "lazy"
    attrs["decoding"] = "async"
    return format_html("<img{}>", flatatt(attrs))
