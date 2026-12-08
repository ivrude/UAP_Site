from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _
from django_ckeditor_5.fields import CKEditor5Field

from apps.core.images import PHOTO_WIDTHS
from apps.core.mixins import AutoSlugModel, ManagedFilesMixin, PublishedQuerySet, TimeStampedModel
from apps.core.validators import UploadTo, image_validators


class Category(AutoSlugModel):
    slug_source = "name"

    name = models.CharField(_("назва"), max_length=120)
    order = models.PositiveIntegerField(_("порядок"), default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = _("категорія")
        verbose_name_plural = _("категорії")

    def __str__(self):
        return self.name


class Project(ManagedFilesMixin, AutoSlugModel, TimeStampedModel):
    image_fields = {"cover": PHOTO_WIDTHS}

    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="projects",
                                 verbose_name=_("категорія"))
    title = models.CharField(_("назва"), max_length=200)
    summary = models.TextField(_("анонс"), max_length=400, help_text=_("1–2 речення для картки проєкту."))
    body = CKEditor5Field(_("повний опис"), config_name="default")
    cover = models.ImageField(_("обкладинка"), upload_to=UploadTo("projects/covers"), blank=True,
                              validators=image_validators)
    cover_alt = models.CharField(_("опис обкладинки (alt)"), max_length=200, blank=True,
                                 help_text=_("Що зображено на фото — для незрячих користувачів."))
    on_home = models.BooleanField(_("на головній"), default=False,
                                  help_text=_("На головній показуються 3–4 проєкти."))
    published = models.BooleanField(_("опубліковано"), default=False)
    order = models.PositiveIntegerField(_("порядок"), default=0)

    objects = PublishedQuerySet.as_manager()

    class Meta:
        ordering = ["order", "-created_at"]
        verbose_name = _("проєкт")
        verbose_name_plural = _("проєкти")

    def __str__(self):
        return self.title

    def clean(self):
        if self.cover and not self.cover_alt_uk:
            raise ValidationError({"cover_alt_uk": _("Додайте опис обкладинки.")})


class ProjectImage(ManagedFilesMixin, models.Model):
    image_fields = {"image": PHOTO_WIDTHS}

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="images",
                                verbose_name=_("проєкт"))
    image = models.ImageField(_("фото"), upload_to=UploadTo("projects/gallery"), validators=image_validators)
    caption = models.CharField(_("підпис / опис фото"), max_length=200,
                               help_text=_("Використовується і як alt-текст."))
    order = models.PositiveIntegerField(_("порядок"), default=0)

    class Meta:
        ordering = ["order", "pk"]
        verbose_name = _("фото проєкту")
        verbose_name_plural = _("фото проєкту (карусель)")

    def __str__(self):
        return self.caption
