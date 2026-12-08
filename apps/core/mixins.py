from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from .slugs import unique_slug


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
