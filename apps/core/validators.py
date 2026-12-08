import os
import uuid

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.utils.deconstruct import deconstructible
from django.utils.translation import gettext_lazy as _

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


image_validators = [FileExtensionValidator(IMAGE_EXTENSIONS), MaxFileSizeValidator(8)]
logo_validators = [FileExtensionValidator(LOGO_EXTENSIONS), MaxFileSizeValidator(2)]
pdf_validators = [FileExtensionValidator(["pdf"]), MaxFileSizeValidator(10)]
