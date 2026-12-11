"""
Publish waiting outbox events to the event bus.

    uv run python manage.py relay_outbox          # one pass
    uv run python manage.py relay_outbox --loop   # keep relaying, once a second (Ctrl+C to stop)
"""
import time

from django.core.management.base import BaseCommand

from pay.events import get_bus
from pay.outbox import relay_outbox


class Command(BaseCommand):
    help = "Publish unpublished outbox events to the event bus (Kafka or in-memory)."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--loop", action="store_true", help="keep running, one pass per second")

    def handle(self, *args, loop: bool = False, **options) -> None:
        bus = get_bus()
        while True:
            sent = relay_outbox(bus)
            self.stdout.write(f"Relayed {sent} event(s).")
            if not loop:
                return
            time.sleep(1)
