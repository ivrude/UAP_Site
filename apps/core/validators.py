import os
import re
import uuid
import xml.etree.ElementTree as ET

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.utils.deconstruct import deconstructible
from django.utils.translation import gettext_lazy as _
from PIL import Image, UnidentifiedImageError

from .images import ALLOWED_FORMATS, MAX_PIXELS, is_svg
from .slugs import make_slug

IMAGE_EXTENSIONS = ["jpg", "jpeg", "png", "webp"]
LOGO_EXTENSIONS = ["svg", "png", "jpg", "jpeg", "webp"]


@deconstructible
class MaxFileSizeValidator:
    def __init__(self, max_mb: int):
        self.max_mb = max_mb

    def __call__(self, file):
        if file and file.size > self.max_mb * 1024 * 1024:
            raise ValidationError(
                _("Файл завеликий: максимум %(max)s МБ."),
                code="file_too_large",
                params={"max": self.max_mb},
            )

    def __eq__(self, other):
        return isinstance(other, MaxFileSizeValidator) and self.max_mb == other.max_mb


def _check_raster(file):
    try:
        file.seek(0)
        with Image.open(file) as img:
            fmt, (w, h) = img.format, img.size
            if w * h > MAX_PIXELS:
                raise ValidationError(
                    _("Зображення завелике: %(mp)s Мп, максимум %(max)s Мп."),
                    code="too_many_pixels", params={"mp": round(w * h / 1e6), "max": MAX_PIXELS // 1_000_000})
            img.verify()
    except ValidationError:
        raise
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError, ValueError):
        raise ValidationError(_("Файл не є зображенням або пошкоджений."), code="invalid_image")
    finally:
        file.seek(0)
    if fmt not in ALLOWED_FORMATS:
        raise ValidationError(_("Дозволені формати: JPEG, PNG, WebP."), code="invalid_format")


# Scripting, embedded documents, and SMIL animation (it can rewrite attributes, e.g. href, after the check).
_SVG_FORBIDDEN_TAGS = {
    "script", "foreignobject", "iframe", "embed", "object", "handler", "listener",
    "animate", "set", "animatemotion", "animatetransform", "animatecolor",
}
_SVG_BAD_SCHEMES = ("javascript:", "vbscript:", "data:")
# Processing instructions other than the XML declaration (e.g. <?xml-stylesheet href="…"?> loads XSLT).
_SVG_PI = re.compile(r"<\?(?!xml[\s?])", re.I)
_SVG_ENCODING = re.compile(r"""<\?xml[^>]*\bencoding\s*=\s*["']([^"']+)""", re.I)
# Browsers ignore whitespace and control characters inside URLs: "java&#9;script:" still runs.
_URL_JUNK = re.compile(r"[\x00-\x20\x7f]+")


def _check_svg(file):
    file.seek(0)
    data = file.read()
    file.seek(0)
    error = ValidationError(
        _("SVG містить небезпечні елементи (скрипти, обробники подій або зовнішні посилання). "
          "Збережіть логотип як PNG або очистіть SVG."), code="unsafe_svg")
    broken = ValidationError(_("Файл SVG пошкоджений."), code="invalid_svg")
    not_utf8 = ValidationError(_("Збережіть SVG у кодуванні UTF-8."), code="invalid_svg")
    # Only UTF-8: the text checks below must see exactly what the XML parser will read
    # (a UTF-16 file hides "<!DOCTYPE" from a byte search).
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise not_utf8
    declared = _SVG_ENCODING.search(text)
    if declared and declared.group(1).strip().lower() not in ("utf-8", "utf8"):
        raise not_utf8
    lowered = text.lower()
    if "<!doctype" in lowered or "<!entity" in lowered or _SVG_PI.search(text):
        raise error
    try:
        root = ET.fromstring(text.encode("utf-8"))
    except ET.ParseError:
        raise broken
    if root.tag.rsplit("}", 1)[-1].lower() != "svg":
        raise broken
    for el in root.iter():
        if el.tag.rsplit("}", 1)[-1].lower() in _SVG_FORBIDDEN_TAGS:
            raise error
        for attr, value in el.attrib.items():
            local = attr.rsplit("}", 1)[-1].lower()
            v = _URL_JUNK.sub("", value).lower()
            if local.startswith("on") or any(scheme in v for scheme in _SVG_BAD_SCHEMES):
                raise error
            if local == "href" and v and not v.startswith("#"):
                raise error
            if local == "style" and _unsafe_css(value.lower()):
                raise error
        if el.tag.rsplit("}", 1)[-1].lower() == "style" and _unsafe_css((el.text or "").lower()):
            raise error


_CSS_URL = re.compile(r"url\(\s*['\"]?\s*([^'\")\s]*)")


def _unsafe_css(css):
    """CSS may only reference fragments inside the same SVG (url(#id)); no @import or external URLs."""
    return "@import" in css or any(not ref.startswith("#") for ref in _CSS_URL.findall(css))


@deconstructible
class ImageContentValidator:
    """Checks the real file content (not just the extension): JPEG/PNG/WebP within the pixel limit,
    or — when ``allow_svg`` — a safe SVG."""

    def __init__(self, allow_svg=False):
        self.allow_svg = allow_svg

    def __call__(self, file):
        if not file:
            return
        if is_svg(getattr(file, "name", "")):
            if not self.allow_svg:
                raise ValidationError(_("Дозволені формати: JPEG, PNG, WebP."), code="invalid_format")
            _check_svg(file)
        else:
            _check_raster(file)

    def __eq__(self, other):
        return isinstance(other, ImageContentValidator) and self.allow_svg == other.allow_svg


@deconstructible
class PdfContentValidator:
    """The file must really be a PDF (``%PDF-`` header), not just have a .pdf extension."""

    def __call__(self, file):
        if not file:
            return
        file.seek(0)
        head = file.read(1024)
        file.seek(0)
        if not head.lstrip().startswith(b"%PDF-"):
            raise ValidationError(_("Файл не є документом PDF."), code="invalid_pdf")

    def __eq__(self, other):
        return isinstance(other, PdfContentValidator)


@deconstructible
class UploadTo:
    """Stores uploads as ``<prefix>/<latin-name>-<random>.<ext>``: readable, ASCII-only, no collisions."""

    def __init__(self, prefix: str):
        self.prefix = prefix

    def __call__(self, instance, filename):
        stem, ext = os.path.splitext(os.path.basename(filename))
        name = make_slug(stem, 60) or "file"
        return f"{self.prefix}/{name}-{uuid.uuid4().hex[:8]}{ext.lower()}"

    def __eq__(self, other):
        return isinstance(other, UploadTo) and self.prefix == other.prefix


image_validators = [FileExtensionValidator(IMAGE_EXTENSIONS), MaxFileSizeValidator(8), ImageContentValidator()]
logo_validators = [FileExtensionValidator(LOGO_EXTENSIONS), MaxFileSizeValidator(2),
                   ImageContentValidator(allow_svg=True)]
pdf_validators = [FileExtensionValidator(["pdf"]), MaxFileSizeValidator(10), PdfContentValidator()]
