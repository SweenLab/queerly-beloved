from getpass import getpass

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from accounts.services import create_first_admin, setup_required, SetupClosed


class Command(BaseCommand):
    help = "Optional trusted-terminal alternative to the first-run web setup."

    def add_arguments(self, parser):
        parser.add_argument("username")

    def handle(self, *args, **options):
        if not setup_required():
            raise CommandError("Initial setup is already complete.")
        password = getpass("Choose administrator password: ")
        if password != getpass("Confirm administrator password: "):
            raise CommandError("Passwords do not match.")
        try:
            create_first_admin(options["username"], password)
        except (ValueError, SetupClosed) as exc:
            raise CommandError(str(exc)) from exc
        except ValidationError as exc:
            raise CommandError("; ".join(exc.messages)) from exc
        self.stdout.write(self.style.SUCCESS("First administrator created."))
