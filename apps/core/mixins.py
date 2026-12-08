import logging
import os

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from .slugs import unique_slug

logger = logging.getLogger(__name__)


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(_("створено"), auto_now_add=True)
    updated_at = models.DateTimeField(_("змінено"), auto_now=True)

    class Meta:
        abstract = True


class AutoSlugModel(models.Model):
    """Fills ``slug`` from the Ukrainian value of ``slug_source`` when left empty."""

    slug_source = "title"

    slug = models.SlugField(
        _("slug (адреса)"),
        max_length=120,
        unique=True,
        blank=True,
        help_text=_("Латиницею. Залиште порожнім — згенерується з української назви."),
    )

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self.slug:
            lang = settings.MODELTRANSLATION_DEFAULT_LANGUAGE
            source = getattr(self, f"{self.slug_source}_{lang}", None) or getattr(self, self.slug_source)
            self.slug = unique_slug(self, source)
        super().save(*args, **kwargs)


class PublishedQuerySet(models.QuerySet):
    def published(self):
        return self.filter(published=True)


class SingletonModel(models.Model):
    """A model with exactly one row (pk=1)."""

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        return 0, {}

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class ManagedFilesMixin(models.Model):
    """Image fields get normalised on upload and WebP renditions after save; replaced or deleted
    files (and their renditions) are removed from storage after the transaction commits.

    ``image_fields``: {field name: rendition widths}; ``file_fields``: other files to clean up.
    """

    image_fields: dict = {}
    file_fields: tuple = ()

    class Meta:
        abstract = True

    def _managed(self):
        return {**{n: w for n, w in self.image_fields.items()}, **{n: () for n in self.file_fields}}

    def save(self, *args, **kwargs):
        from django.core.files.base import ContentFile
        from django.db import transaction

        from .images import delete_with_renditions, is_svg, make_renditions, normalize

        managed = self._managed()
        old = {}
        if self.pk and managed:
            old = type(self)._default_manager.filter(pk=self.pk).values(*managed).first() or {}

        fresh = []
        for name in self.image_fields:
            f = getattr(self, name)
            if f and not f._committed and not is_svg(f.name):
                data, ext = normalize(f)
                stem = os.path.splitext(os.path.basename(f.name))[0]
                setattr(self, name, ContentFile(data, name=stem + ext))
                fresh.append(name)
            elif f and not f._committed:
                fresh.append(name)
        super().save(*args, **kwargs)

        for name in fresh:
            f = getattr(self, name)
            try:
                make_renditions(f.name, self.image_fields[name])
            except Exception:
                logger.exception("Could not create renditions for %s", f.name)

        for name, widths in managed.items():
            previous, current = old.get(name), getattr(self, name).name
            if previous and previous != current:
                transaction.on_commit(lambda p=previous, w=widths: delete_with_renditions(p, w))

    def delete_files(self):
        from django.db import transaction

        from .images import delete_with_renditions

        for name, widths in self._managed().items():
            stored = getattr(self, name).name
            if stored:
                transaction.on_commit(lambda p=stored, w=widths: delete_with_renditions(p, w))
