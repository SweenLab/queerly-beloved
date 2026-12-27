from django.core.management.base import BaseCommand

from accounts.services import setup_code, setup_required


class Command(BaseCommand):
    help = "Show the one-time web setup code on the trusted server, only before setup."

    def handle(self, *args, **options):
        if setup_required():
            self.stdout.write("Queerly Beloved first-run setup code: " + setup_code())
            self.stdout.write("Open the web UI to create your administrator. Keep this code private.")
