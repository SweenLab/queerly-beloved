from django.conf import settings
from django.db import models


class AccountState(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="account_state",
    )
    must_change_password = models.BooleanField(default=True)
    password_changed_at = models.DateTimeField(null=True, blank=True)


class LoginAttempt(models.Model):
    key = models.CharField(max_length=64, primary_key=True)
    count = models.PositiveIntegerField(default=0)
    expires_at = models.DateTimeField(db_index=True)


class InstanceSetup(models.Model):
    """Persistent one-time setup lock, independent of the user table."""

    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    completed = models.BooleanField(default=False)
