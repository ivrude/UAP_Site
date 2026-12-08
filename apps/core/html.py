"""Server-side sanitising of rich text from the admin (CKEditor 5).

The editor only produces the markup below, but the admin accepts any POSTed HTML, so a staff account
(or a stolen session) could store a script that runs for every visitor — including superusers, since
the public site and the admin share one origin. Everything outside this allow-list is removed.
"""
import nh3
from django.utils.safestring import mark_safe

# Matches the CKEditor toolbar in settings.CKEDITOR_5_CONFIGS (headings, bold/italic, link, lists,
# quote, table). CKEditor wraps tables in <figure class="table">.
TAGS = {
    "p", "br", "h2", "h3", "strong", "b", "em", "i", "a", "ul", "ol", "li", "blockquote",
    "figure", "table", "caption", "colgroup", "col", "thead", "tbody", "tfoot", "tr", "th", "td",
}
ATTRIBUTES = {
    "a": {"href"},  # target: only "_blank", see tag_attribute_values
    "th": {"colspan", "rowspan", "scope"},
    "td": {"colspan", "rowspan"},
    "col": {"span"},
}
URL_SCHEMES = {"http", "https", "mailto", "tel"}


def clean_html(value):
    """Allow-listed HTML; ``<script>``/``<style>`` are dropped together with their content.
    Links keep only http(s)/mailto/tel URLs, ``target`` only ``_blank``, and get rel="noopener noreferrer"."""
    if not value:
        return value or ""
    return nh3.clean(
        str(value),
        tags=TAGS,
        clean_content_tags={"script", "style"},
        attributes=ATTRIBUTES,
        tag_attribute_values={"a": {"target": {"_blank"}}},
        url_schemes=URL_SCHEMES,
        link_rel="noopener noreferrer",
    )


def safe_html(value):
    return mark_safe(clean_html(value))
