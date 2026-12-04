from argparse import ArgumentTypeError
from datetime import datetime

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Q
from django.utils import timezone
from easyaudit.models import CRUDEvent

from nofos.history_index import ROOTS, SECTIONS, SUBSECTIONS, backfill_history_index
from nofos.models import DocumentAuditEvent


def parse_since(value):
    try:
        return timezone.make_aware(datetime.strptime(value, "%Y-%m-%d"))
    except ValueError as error:
        raise ArgumentTypeError("--since must be YYYY-MM-DD") from error


class Command(BaseCommand):
    help = "Populate missing document audit index rows after rollout or bulk imports."

    def add_arguments(self, parser):
        parser.add_argument("--database", default="default")
        parser.add_argument("--chunk-size", type=int, default=100)
        parser.add_argument(
            "--since",
            type=parse_since,
            help="Only index and check events at or after this UTC date (YYYY-MM-DD).",
        )
        parser.add_argument(
            "--check",
            action="store_true",
            help="Read-only completeness check; fail if any relevant event is not indexed.",
        )

    def handle(self, *args, **options):
        size = options["chunk_size"]
        if not 1 <= size <= 1000:
            raise CommandError("--chunk-size must be between 1 and 1000")
        if options["check"]:
            relevant = Q()
            for app_label, model in sorted(ROOTS | SECTIONS | SUBSECTIONS):
                relevant |= Q(
                    content_type__app_label=app_label, content_type__model=model
                )
            alias = options["database"]
            events = CRUDEvent.objects.using(alias).filter(relevant)
            if options["since"]:
                events = events.filter(datetime__gte=options["since"])
            missing = events.exclude(
                pk__in=DocumentAuditEvent.objects.using(alias).values("event_id")
            ).count()
            if missing:
                window = (
                    f" since {options['since'].date().isoformat()}"
                    if options["since"]
                    else ""
                )
                raise CommandError(
                    f"Document audit index incomplete{window}: {missing} events missing. Keep indexed reads disabled."
                )
            if options["since"]:
                self.stdout.write(
                    "Document audit index scoped check complete since "
                    f"{options['since'].date().isoformat()}: 0 events missing. "
                    "This does not verify full-history readiness; run --check "
                    "without --since before enabling indexed history reads."
                )
                return
            self.stdout.write("Document audit index complete: 0 events missing.")
            return
        result = backfill_history_index(
            using=options["database"], chunk_size=size, since=options["since"]
        )
        window = (
            f" since {options['since'].date().isoformat()}" if options["since"] else ""
        )
        self.stdout.write(
            f"Document audit index{window}: {result['indexed']} resolved, "
            f"{result['unresolved']} unresolved ownership."
        )
