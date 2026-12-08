from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.validators import UploadTo, image_validators


class TeamMember(models.Model):
    name = models.CharField(_("імʼя та прізвище"), max_length=150)
    position = models.CharField(_("посада"), max_length=200)
    photo = models.ImageField(_("фото"), upload_to=UploadTo("team"), blank=True, validators=image_validators)
    order = models.PositiveIntegerField(_("порядок"), default=0)

    class Meta:
        ordering = ["order", "pk"]
        verbose_name = _("член команди")
        verbose_name_plural = _("команда")

    def __str__(self):
        return self.name
