from django.db import models
from django.utils.translation import gettext_lazy as _


class Message(models.Model):
    class Type(models.TextChoices):
        TENDER = "tender", _("Тендер")
        EQUIPMENT_SERVICES = "equipment_services", _("Обладнання та послуги")
        PARTNERSHIP = "partnership", _("Партнерство")
        VACANCY = "vacancy", _("Вакансія")

    name = models.CharField(_("імʼя"), max_length=150)
    email = models.EmailField(_("email"))
    type = models.CharField(_("тип звернення"), max_length=32, choices=Type.choices)
    text = models.TextField(_("повідомлення"), max_length=5000)
    consent = models.BooleanField(_("згода на обробку даних"), default=False)
    created_at = models.DateTimeField(_("отримано"), auto_now_add=True)
    processed = models.BooleanField(_("опрацьовано"), default=False)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("звернення")
        verbose_name_plural = _("звернення")

    def __str__(self):
        return f"{self.get_type_display()}: {self.name}"
