from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django_ckeditor_5.fields import CKEditor5Field

from apps.core.images import PHOTO_WIDTHS
from apps.core.mixins import AutoSlugModel, ManagedFilesMixin, PublishedQuerySet, TimeStampedModel
from apps.core.validators import UploadTo, image_validators


class NewsPost(ManagedFilesMixin, AutoSlugModel, TimeStampedModel):
    image_fields = {"cover": PHOTO_WIDTHS}

    title = models.CharField(_("заголовок"), max_length=200)
    summary = models.TextField(_("анонс"), max_length=400)
    body = CKEditor5Field(_("текст"), config_name="default")
    cover = models.ImageField(_("обкладинка"), upload_to=UploadTo("news"), blank=True, validators=image_validators)
    cover_alt = models.CharField(_("опис обкладинки (alt)"), max_length=200, blank=True)
    date = models.DateField(_("дата"), default=timezone.localdate)
    published = models.BooleanField(_("опубліковано"), default=False)

    objects = PublishedQuerySet.as_manager()

    class Meta:
        ordering = ["-date", "-created_at"]
        verbose_name = _("новина")
        verbose_name_plural = _("новини")

    def __str__(self):
        return self.title

    def clean(self):
        if self.cover and not self.cover_alt_uk:
            raise ValidationError({"cover_alt_uk": _("Додайте опис обкладинки.")})
