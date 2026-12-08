"""SEO helpers: absolute URLs, canonical/alternate links, meta descriptions, JSON-LD."""
import json
import re
from html import unescape

from django.conf import settings
from django.urls import translate_url
from django.utils.html import strip_tags
from django.utils.safestring import mark_safe

# Query parameters that make a different page; everything else (utm_*, fbclid…) is dropped from canonical.
CANONICAL_PARAMS = ("category", "page")
DESCRIPTION_MAX = 160
OG_LOCALES = {"uk": "uk_UA", "en": "en_US"}


def base_url(request):
    return settings.SITE_URL or f"{request.scheme}://{request.get_host()}"


def absolute(request, url):
    if not url or url.startswith(("http://", "https://")):
        return url
    return base_url(request) + url


def kept_query(request):
    parts = []
    for key in CANONICAL_PARAMS:
        value = request.GET.get(key, "")
        if value and not (key == "page" and value == "1"):
            parts.append((key, value))
    from urllib.parse import urlencode
    return ("?" + urlencode(parts)) if parts else ""


def page_url(request, lang=None):
    """Absolute canonical URL of the current page, optionally in another language."""
    path = translate_url(request.path, lang) if lang else request.path
    return absolute(request, path + kept_query(request))


def x_default_url(request):
    """Unprefixed URL: LocaleMiddleware redirects it to the visitor's language (same as Django's sitemap)."""
    code = settings.LANGUAGE_CODE
    return page_url(request, code).replace(f"/{code}/", "/", 1)


def meta_description(text, fallback=""):
    """Plain text without markup, collapsed whitespace, at most ~160 chars cut at a word boundary."""
    text = " ".join(unescape(strip_tags(str(text or ""))).split()) or " ".join(str(fallback).split())
    if len(text) <= DESCRIPTION_MAX:
        return text
    cut = text[:DESCRIPTION_MAX - 1]
    cut = cut[:cut.rfind(" ")] if " " in cut else cut
    return re.sub(r"[\s,;:.—–-]+$", "", cut) + "…"


_JSON_ESCAPES = {ord("<"): "\\u003C", ord(">"): "\\u003E", ord("&"): "\\u0026"}


def json_ld(data):
    """<script type="application/ld+json"> that text from the admin cannot break out of."""
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), default=str).translate(_JSON_ESCAPES)
    return mark_safe(f'<script type="application/ld+json">{payload}</script>')
