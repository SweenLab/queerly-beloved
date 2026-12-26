from getpass import getpass

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import AccountState
from accounts.services import normalize_username


class Command(BaseCommand):
    help = "Create the first administrator interactively from the trusted server terminal."

    def add_arguments(self, parser):
        parser.add_argument("username")

    @transaction.atomic
    def handle(self, *args, **options):
        model = get_user_model()
        if model.objects.filter(is_superuser=True).exists():
            raise CommandError("An administrator already exists.")
        try:
            username = normalize_username(options["username"])
        except ValueError as exc:
            raise CommandError(str(exc)) from exc
        if model.objects.filter(username__iexact=username).exists():
            raise CommandError("That username already exists.")
        password = getpass("Choose administrator password: ")
        if password != getpass("Confirm administrator password: "):
            raise CommandError("Passwords do not match.")
        user = model(username=username, is_superuser=True, is_staff=True)
        try:
            validate_password(password, user=user)
        except ValidationError as exc:
            raise CommandError("; ".join(exc.messages)) from exc
        user.set_password(password)
        user.save()
        AccountState.objects.create(
            user=user, must_change_password=False, password_changed_at=timezone.now(),
        )
        self.stdout.write(self.style.SUCCESS("First administrator created."))
