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


@register.filter
def rich(value):
    """Rich text from the admin, sanitised against an allow-list (use instead of ``|safe``)."""
    from apps.core.html import safe_html
    return safe_html(value)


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


# ---------- SEO ----------

def _site_name():
    from django.utils.translation import gettext as _
    return "Укратомприлад — " + _("Корпорація «Українські атомні прилади та системи»")


@register.inclusion_tag("includes/seo.html", takes_context=True)
def seo_meta(context, title="", description="", image=None, og_type="website", noindex=False):
    """description, robots, canonical, hreflang, Open Graph and Twitter Card for the current page."""
    from django.conf import settings
    from django.templatetags.static import static
    from django.utils.translation import get_language
    from django.utils.translation import gettext as _

    from apps.core import seo

    request = context["request"]
    lang = get_language()
    default_description = _("Проєктуємо, виготовляємо та супроводжуємо системи радіаційного контролю, об’єкти "
                            "атомної та теплової енергетики — від Чорнобильської зони відчуження до міст України.")
    if image:
        image_url, image_size = seo.absolute(request, image.url), None
    else:
        image_url, image_size = seo.absolute(request, static("img/og-default.png")), (1200, 630)
    indexable = settings.SEO_INDEX and not noindex
    return {
        "description": seo.meta_description(description, default_description),
        "noindex": not indexable,
        "show_links": not noindex,  # error pages: no canonical/alternates
        "canonical": seo.page_url(request),
        "alternates": [(code, seo.page_url(request, code)) for code, _name in settings.LANGUAGES],
        "x_default": seo.x_default_url(request),
        "og_title": title or _site_name(),
        "og_type": og_type,
        "og_image": image_url,
        "og_image_size": image_size,
        "og_locale": seo.OG_LOCALES.get(lang, lang),
        "og_locale_alt": [seo.OG_LOCALES.get(c, c) for c, _n in settings.LANGUAGES if c != lang],
        "site_name": "Укратомприлад",
    }


@register.simple_tag(takes_context=True)
def organization_ld(context):
    from django.templatetags.static import static
    from django.urls import reverse
    from django.utils.translation import gettext as _

    from apps.core import seo

    request, s = context["request"], context.get("site_settings")
    # TODO: official English company name (owner will provide); until then the Ukrainian one is used
    data = {
        "@context": "https://schema.org", "@type": "Organization",
        "name": "Укратомприлад",
        "legalName": _("Корпорація «Українські атомні прилади та системи»"),
        "url": seo.absolute(request, reverse("core:home")),
        "logo": seo.absolute(request, static("img/logo.png")),
        "foundingDate": "2003",
    }
    if s:
        if s.address:
            data["address"] = " ".join(s.address.split())
        phones = [p for p in (s.phone_primary, s.phone_secondary) if p]
        if phones:
            data["telephone"] = phones[0]
            data["contactPoint"] = [{"@type": "ContactPoint", "telephone": p, "contactType": "customer service"}
                                    for p in phones]
        if s.email:
            data["email"] = s.email
        same_as = [u for u in (s.facebook_url, s.linkedin_url, s.youtube_url) if u]
        if same_as:
            data["sameAs"] = same_as
    return seo.json_ld(data)


@register.simple_tag(takes_context=True)
def breadcrumbs_ld(context, current, parent_url="", parent_title=""):
    from django.urls import reverse
    from django.utils.translation import gettext as _

    from apps.core import seo

    request = context["request"]
    trail = [(_("Головна"), reverse("core:home"))]
    if parent_url:
        trail.append((parent_title, parent_url))
    trail.append((current, request.path))
    return seo.json_ld({
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [{"@type": "ListItem", "position": i, "name": str(name),
                             "item": seo.absolute(request, url)} for i, (name, url) in enumerate(trail, 1)],
    })


@register.simple_tag(takes_context=True)
def news_ld(context, post):
    from django.templatetags.static import static
    from django.urls import reverse

    from apps.core import seo

    request = context["request"]
    data = {
        "@context": "https://schema.org", "@type": "NewsArticle",
        "headline": post.title[:110],
        "description": seo.meta_description(post.summary),
        "datePublished": post.date.isoformat(),
        "dateModified": post.updated_at.isoformat(),
        "mainEntityOfPage": seo.page_url(request),
        "publisher": {"@type": "Organization", "name": "Укратомприлад",
                      "logo": {"@type": "ImageObject", "url": seo.absolute(request, static("img/logo.png"))},
                      "url": seo.absolute(request, reverse("core:home"))},
    }
    if post.cover:
        data["image"] = [seo.absolute(request, post.cover.url)]
    return seo.json_ld(data)
