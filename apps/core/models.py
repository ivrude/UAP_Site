from django.db import models
from django.utils.translation import gettext_lazy as _
from django_ckeditor_5.fields import CKEditor5Field

from .mixins import SingletonModel


class SiteSettings(SingletonModel):
    phone_primary = models.CharField(_("телефон основний"), max_length=32, blank=True,
                                     help_text=_("У міжнародному форматі, напр. +380 44 000 00 00"))
    phone_secondary = models.CharField(_("телефон додатковий"), max_length=32, blank=True)
    email = models.EmailField(_("email для звʼязку"), blank=True)
    address = models.TextField(_("адреса"), blank=True)

    facebook_url = models.URLField(_("Facebook"), blank=True)
    linkedin_url = models.URLField(_("LinkedIn"), blank=True)
    youtube_url = models.URLField(_("YouTube"), blank=True)

    footer_text = models.TextField(_("текст у підвалі"), blank=True)
    privacy_body = CKEditor5Field(_("політика конфіденційності"), blank=True, config_name="default")
    updated_at = models.DateTimeField(_("змінено"), auto_now=True)

    class Meta:
        verbose_name = _("налаштування сайту")
        verbose_name_plural = _("налаштування сайту")

    def __str__(self):
        return str(_("Налаштування сайту"))


class Fact(models.Model):
    """A figure in the «facts» strip on the home page (e.g. «2003 — рік заснування»)."""

    settings = models.ForeignKey(SiteSettings, on_delete=models.CASCADE, related_name="facts")
    value = models.CharField(_("значення"), max_length=16, help_text=_("Напр. 2003, 40+"))
    label = models.CharField(_("підпис"), max_length=120)
    order = models.PositiveIntegerField(_("порядок"), default=0)

    class Meta:
        ordering = ["order", "pk"]
        verbose_name = _("факт")
        verbose_name_plural = _("факти (цифри на головній)")

    def __str__(self):
        return f"{self.value} {self.label}"
