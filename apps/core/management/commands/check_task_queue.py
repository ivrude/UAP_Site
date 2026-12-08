"""Healthcheck for the `worker` service: fails if queued tasks are not being picked up."""
import datetime

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Min
from django.utils import timezone
from django_tasks_db.models import DBTaskResult


class Command(BaseCommand):
    help = "Exit with an error if a READY task has been waiting longer than --max-wait seconds."

    def add_arguments(self, parser):
        parser.add_argument("--max-wait", type=int, default=300)

    def handle(self, *args, max_wait, **options):
        # ready() = READY and due now (tasks without a delay carry a far-future sentinel run_after)
        oldest = DBTaskResult.objects.ready().aggregate(oldest=Min("enqueued_at"))["oldest"]
        if oldest and timezone.now() - oldest > datetime.timedelta(seconds=max_wait):
            raise CommandError(f"Task queue stalled: oldest ready task enqueued at {oldest:%Y-%m-%d %H:%M:%S}")
        self.stdout.write("ok")
