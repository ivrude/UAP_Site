from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django_ckeditor_5.fields import CKEditor5Field

from apps.core.mixins import AutoSlugModel, TimeStampedModel


class VacancyQuerySet(models.QuerySet):
    def active(self):
        return self.filter(active=True)


class Vacancy(AutoSlugModel, TimeStampedModel):
    title = models.CharField(_("назва посади"), max_length=200)
    summary = models.TextField(_("анонс"), max_length=400)
    body = CKEditor5Field(_("опис"), config_name="default")
    date = models.DateField(_("дата"), default=timezone.localdate)
    active = models.BooleanField(_("активна"), default=False,
                                 help_text=_("Лише активні вакансії показуються на сайті."))

    objects = VacancyQuerySet.as_manager()

    class Meta:
        ordering = ["-date", "-created_at"]
        verbose_name = _("вакансія")
        verbose_name_plural = _("вакансії")

    def __str__(self):
        return self.title
