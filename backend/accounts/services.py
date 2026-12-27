"""Account provisioning uses local credentials; no email delivery is required."""
import re
import secrets
import string
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac

from .models import AccountState, InstanceSetup, LoginAttempt

TEMP_PASSWORD_LENGTH = 8
TEMP_ALPHABET = string.ascii_letters + string.digits
WINDOW = timedelta(minutes=15)


def normalize_username(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9._-]{1,150}", value):
        raise ValueError("Use 1–150 letters, digits, dots, underscores or hyphens.")
    return value.lower()


class SetupClosed(Exception):
    pass


def setup_required():
    return (
        not InstanceSetup.objects.filter(pk=1, completed=True).exists()
        and not get_user_model().objects.exists()
    )


def setup_code():
    # A high-entropy instance-specific code derived from the persistent
    # Django secret. It is never returned through the web API.
    return salted_hmac(
        "qb-initial-admin-setup-v1", "first-admin", algorithm="sha256",
    ).hexdigest()[:24]


def valid_setup_code(value):
    return isinstance(value, str) and len(value) == 24 and constant_time_compare(value, setup_code())


@transaction.atomic
def create_first_admin(username, password):
    # The singleton row serializes competing requests across all web
    # workers and the optional trusted terminal bootstrap command.
    lock, _ = InstanceSetup.objects.get_or_create(pk=1)
    lock = InstanceSetup.objects.select_for_update().get(pk=lock.pk)
    model = get_user_model()
    if lock.completed or model.objects.exists():
        raise SetupClosed("Initial setup is already complete. Sign in instead.")
    username = normalize_username(username)
    if not isinstance(password, str) or not 0 < len(password) <= 1024:
        raise ValueError("Provide a valid password.")
    user = model(username=username, is_superuser=True, is_staff=True)
    validate_password(password, user=user)
    user.set_password(password)
    user.save()
    AccountState.objects.create(
        user=user, must_change_password=False, password_changed_at=timezone.now(),
    )
    lock.completed = True
    lock.save(update_fields=["completed"])
    return user


def temporary_password():
    return "".join(secrets.choice(TEMP_ALPHABET) for _ in range(TEMP_PASSWORD_LENGTH))


def account_ready(user):
    if not user.is_authenticated or not user.is_active:
        return False
    return AccountState.objects.filter(user=user, must_change_password=False).exists()


@transaction.atomic
def provision_user(username):
    username = normalize_username(username)
    user_model = get_user_model()
    if user_model.objects.filter(username__iexact=username).exists():
        raise ValueError("That username already exists.")
    password = temporary_password()
    user = user_model.objects.create_user(username=username, password=password)
    AccountState.objects.create(user=user, must_change_password=True)
    return user, password


@transaction.atomic
def reset_user_password(user):
    user = get_user_model().objects.select_for_update().get(pk=user.pk)
    if user.is_superuser or not user.is_active:
        raise ValueError("Only active non-administrator accounts can be reset here.")
    password = temporary_password()
    user.set_password(password)
    user.save(update_fields=["password"])
    AccountState.objects.update_or_create(
        user=user, defaults={"must_change_password": True, "password_changed_at": None},
    )
    return password


def _throttle_key(label, value):
    return salted_hmac("qb-login-" + label, value, algorithm="sha256").hexdigest()


@transaction.atomic
def reserve_login_attempt(username, remote_addr):
    """Reserve before checking credentials, including under concurrent requests."""
    now = timezone.now()
    limits = [
        (_throttle_key("username", username), 5),
        (_throttle_key("address", remote_addr), 30),
    ]
    rows = []
    for key, limit in sorted(limits):
        row, _ = LoginAttempt.objects.get_or_create(
            key=key, defaults={"expires_at": now + WINDOW},
        )
        row = LoginAttempt.objects.select_for_update().get(pk=key)
        if row.expires_at <= now:
            row.count = 0
            row.expires_at = now + WINDOW
        if row.count >= limit:
            return False
        rows.append(row)
    for row in rows:
        row.count += 1
        row.save(update_fields=["count", "expires_at"])
    return True


def clear_username_attempts(username):
    LoginAttempt.objects.filter(key=_throttle_key("username", username)).delete()
