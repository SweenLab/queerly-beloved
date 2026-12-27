# Local account authentication

No registration links or email services are required. The trusted instance administrator creates accounts with usernames. The backend generates an eight-character cryptographically random alphanumeric temporary password, hashes it through Django, and returns it once in a non-cacheable administrative response. The administrator passes it to the intended recipient outside the app. No temporary password is stored in plaintext.

On login, an account with a temporary password can access only account/session actions, not authenticated planning endpoints. The user must choose a different password accepted by Django's password validators. Password reset changes the password hash and revokes existing sessions. A password is not included in any account lookup response.

## Initial setup

The first visit to a fresh instance opens the web administrator setup form. Obtain the instance-specific one-time code from the app container logs, then choose and confirm the username/password in the web UI. The code is derived from the persistent Django secret and is not exposed by the API; the setup POST uses CSRF protection and the database serializes the one-time claim. Once setup succeeds, it is permanently closed, even if all users are later removed outside the app. Existing installations with users are marked complete during migration. The trusted terminal command `python manage.py bootstrap_admin <username>` remains an optional alternative, not a required deploy step.

All user-selected passwords must be at least six characters and still pass the similarity and common-password validators; numeric-only passwords are allowed. Generated temporary passwords remain eight characters. Longer, unique passwords are strongly recommended.

## Limits and remaining work

- Login attempts are limited to five per normalized username and thirty per connecting address in a 15-minute window. A successful login clears the username counter. Reverse-proxy address handling must be configured and tested for deployment; do not trust arbitrary forwarding headers. Expired throttle rows require periodic cleanup before production.
- The initial username policy is case-insensitive ASCII letters, numbers, underscores, dots and hyphens.
- Session cookies and CSRF protection are enabled; production expects HTTPS.
- Instance administrator account provisioning and password reset are implemented. Account listing, deactivation/reactivation, guarded deletion, per-wedding permissions, and React login/password-change screens are implemented. Account recovery and deployment hardening still require refinement.
- The DRF default permission requires a ready account, but each future planning endpoint also needs explicit wedding membership and module/document visibility checks.
- Before production release, run PostgreSQL concurrency and authentication integration tests, secure the deployment, and test the end-to-end web flow.
