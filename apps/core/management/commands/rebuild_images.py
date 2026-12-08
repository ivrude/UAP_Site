"""(Re)create WebP renditions for all stored images, e.g. after deploy or a change of widths."""
from django.apps import apps
from django.core.management.base import BaseCommand

from apps.core.images import make_renditions
from apps.core.mixins import ManagedFilesMixin


class Command(BaseCommand):
    help = "Create WebP renditions (srcset) for every stored image."

    def handle(self, *args, **options):
        done = failed = 0
        for model in apps.get_models():
            if not issubclass(model, ManagedFilesMixin) or not model.image_fields:
                continue
            for obj in model._default_manager.all().iterator():
                for name, widths in model.image_fields.items():
                    f = getattr(obj, name)
                    if not f:
                        continue
                    try:
                        if make_renditions(f.name, widths):
                            done += 1
                    except Exception as exc:  # missing or broken file: report and continue
                        failed += 1
                        self.stderr.write(f"{model.__name__} #{obj.pk} {name}: {exc}")
        self.stdout.write(self.style.SUCCESS(f"Renditions created for {done} image(s); {failed} failed."))
