"""Account provisioning uses local credentials; no email delivery is required."""
import re
import secrets
import string
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import AccountState, LoginAttempt

TEMP_PASSWORD_LENGTH = 8
TEMP_ALPHABET = string.ascii_letters + string.digits
WINDOW = timedelta(minutes=15)


def normalize_username(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9._-]{1,150}", value):
        raise ValueError("Use 1–150 letters, digits, dots, underscores or hyphens.")
    return value.lower()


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
