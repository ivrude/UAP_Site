from django.db.models.signals import post_delete, pre_save
from django.dispatch import receiver
from django_ckeditor_5.fields import CKEditor5Field

from .html import clean_html
from .mixins import ManagedFilesMixin


@receiver(post_delete)
def delete_managed_files(sender, instance, **kwargs):
    """Remove stored files (and image renditions) of any ManagedFilesMixin model on delete."""
    if isinstance(instance, ManagedFilesMixin):
        instance.delete_files()


@receiver(pre_save)
def sanitize_rich_text(sender, instance, raw=False, **kwargs):
    """Clean every rich-text (CKEditor 5) column before it is stored, whatever saved it (admin, shell,
    fixtures excluded). Templates clean again on output (``|rich``), so old rows are safe too."""
    if raw:
        return
    for field in sender._meta.concrete_fields:
        if isinstance(field, CKEditor5Field):
            value = getattr(instance, field.attname)
            if value:
                setattr(instance, field.attname, clean_html(value))
