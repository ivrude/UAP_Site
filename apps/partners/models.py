from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.images import LOGO_WIDTHS
from apps.core.mixins import ManagedFilesMixin
from apps.core.validators import UploadTo, logo_validators, pdf_validators


class PartnerQuerySet(models.QuerySet):
    def active(self):
        return self.filter(active=True)


class Partner(ManagedFilesMixin, models.Model):
    image_fields = {"logo": LOGO_WIDTHS}

    name = models.CharField(_("назва"), max_length=200)
    logo = models.FileField(_("логотип"), upload_to=UploadTo("partners"), blank=True, validators=logo_validators,
                            help_text=_("SVG або PNG/JPG/WebP до 2 МБ. Без логотипа партнер показується текстом."))
    url = models.URLField(_("сайт"), blank=True)
    group = models.CharField(_("група"), max_length=120, blank=True,
                             help_text=_("Напр. «Виробники», «Наукові організації»."))
    order = models.PositiveIntegerField(_("порядок"), default=0)
    active = models.BooleanField(_("показувати"), default=True)

    objects = PartnerQuerySet.as_manager()

    class Meta:
        ordering = ["order", "name"]
        verbose_name = _("партнер")
        verbose_name_plural = _("партнери")

    def __str__(self):
        return self.name


class Certificate(ManagedFilesMixin, models.Model):
    file_fields = ("file",)

    name = models.CharField(_("назва"), max_length=120, help_text=_("Напр. ISO 9001:2015"))
    sub_name = models.CharField(_("підпис"), max_length=200, blank=True,
                                help_text=_("Напр. «Система управління якістю»."))
    file = models.FileField(_("файл PDF"), upload_to=UploadTo("certificates"), validators=pdf_validators,
                            help_text=_("Лише PDF, до 10 МБ."))
    order = models.PositiveIntegerField(_("порядок"), default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = _("сертифікат")
        verbose_name_plural = _("сертифікати")

    def __str__(self):
        return self.name
