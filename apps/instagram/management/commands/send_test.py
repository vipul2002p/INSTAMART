from django.core.management.base import BaseCommand, CommandError
from apps.instagram.services import send_text_message


class Command(BaseCommand):
    help = "Send a test Instagram DM to a given IGSID."

    def add_arguments(self, parser):
        parser.add_argument("igsid", type=str, help="Instagram-scoped ID of the recipient")
        parser.add_argument("text", type=str, help="Message text")

    def handle(self, *args, **options):
        try:
            result = send_text_message(options["igsid"], options["text"])
        except RuntimeError as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(self.style.SUCCESS(f"Sent. Response: {result}"))