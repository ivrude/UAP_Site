from django.db.models.signals import post_delete
from django.dispatch import receiver

from .mixins import ManagedFilesMixin


@receiver(post_delete)
def delete_managed_files(sender, instance, **kwargs):
    """Remove stored files (and image renditions) of any ManagedFilesMixin model on delete."""
    if isinstance(instance, ManagedFilesMixin):
        instance.delete_files()
