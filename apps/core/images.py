"""Uploaded images: normalisation (orientation, EXIF removal, max size) and WebP renditions for srcset."""
import io
import logging
import os

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from PIL import Image, ImageOps

logger = logging.getLogger(__name__)

PHOTO_WIDTHS = (480, 960, 1600)
LOGO_WIDTHS = (200, 400)
MAX_SIDE = 2560
MAX_PIXELS = 40_000_000
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}

# Pillow's own decompression-bomb guard is a backstop; our validator reports a friendlier error first.
Image.MAX_IMAGE_PIXELS = MAX_PIXELS * 2


def is_svg(name):
    return bool(name) and name.lower().endswith(".svg")


def rendition_name(name, width):
    root, _ = os.path.splitext(name)
    return f"{root}.w{width}.webp"


def rendition_names(name, widths):
    return [rendition_name(name, w) for w in widths]


def normalize(uploaded):
    """Return (bytes, ext) of an upload re-encoded without metadata, upright and at most MAX_SIDE px."""
    uploaded.seek(0)
    with Image.open(uploaded) as src:
        fmt = src.format
        icc = src.info.get("icc_profile")
        img = ImageOps.exif_transpose(src)  # applies and drops the EXIF orientation
        img.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
        out = io.BytesIO()
        extra = {"icc_profile": icc} if icc else {}
        if fmt == "PNG":
            img.save(out, "PNG", optimize=True, **extra)
            ext = ".png"
        elif fmt == "WEBP":
            img.save(out, "WEBP", quality=85, method=6, **extra)
            ext = ".webp"
        else:
            if img.mode not in ("RGB", "L"):
                img = img.convert("RGB")
            img.save(out, "JPEG", quality=85, optimize=True, progressive=True, **extra)
            ext = ".jpg"
    return out.getvalue(), ext


def make_renditions(name, widths, storage=default_storage):
    """Create WebP copies of a stored image at the given widths (never upscaled beyond the original)."""
    if not name or is_svg(name):
        return []
    created = []
    with storage.open(name, "rb") as fh, Image.open(fh) as src:
        src.load()
        base = src.convert("RGBA") if src.mode in ("P", "LA", "RGBA") else src.convert("RGB")
    for width in widths:
        img = base.copy()
        if img.width > width:
            img.thumbnail((width, width * 10), Image.LANCZOS)
        out = io.BytesIO()
        img.save(out, "WEBP", quality=80, method=6)
        target = rendition_name(name, width)
        if storage.exists(target):
            storage.delete(target)
        storage.save(target, ContentFile(out.getvalue()))
        created.append(target)
    return created


def delete_with_renditions(name, widths, storage=default_storage):
    if not name:
        return
    for target in [name, *rendition_names(name, widths)]:
        try:
            if storage.exists(target):
                storage.delete(target)
        except OSError:
            logger.exception("Could not delete media file %s", target)


def srcset(fieldfile, widths, storage=default_storage):
    """``url 480w, url 960w, …`` for renditions that exist, or "" (e.g. SVG or not generated yet)."""
    if not fieldfile or is_svg(fieldfile.name):
        return ""
    parts = []
    for width in widths:
        target = rendition_name(fieldfile.name, width)
        if storage.exists(target):
            parts.append(f"{storage.url(target)} {width}w")
    return ", ".join(parts)


def smallest_url(fieldfile, widths, storage=default_storage):
    if fieldfile and not is_svg(fieldfile.name):
        target = rendition_name(fieldfile.name, widths[0])
        if storage.exists(target):
            return storage.url(target)
    return fieldfile.url if fieldfile else ""
