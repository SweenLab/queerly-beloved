# Self-hosting Queerly Beloved

The shipped Compose stack uses PostgreSQL, persistent upload storage and an automatically initialized local database password and Django secret. No .env file or external email service is required.

Run `docker compose up -d` with docker-compose.yml. Once the application is healthy, create the first local administrator:

```bash
docker compose exec app /app/entrypoint.sh python manage.py bootstrap_admin sween
```

Choose and confirm the administrator password interactively. Sign in at port 8080 on the server. This bootstrap command runs only from the trusted host; it refuses to create another first admin.

For the default local HTTP deployment, secure-cookie mode is disabled. Keep this port on the trusted local network or tailnet, not directly public. For production HTTPS, set `QB_SECURE_COOKIES: "1"`, restrict `DJANGO_ALLOWED_HOSTS` to your address/hostname, and configure the trusted proxy and `DJANGO_CSRF_TRUSTED_ORIGINS` if required. Back up database, uploads and secret volumes together. Never use `docker compose down -v` unless intentionally deleting all persistent wedding data.

The app does not require OCR, online RSVP, a wedding website, external authentication, or paid integration keys. Map viewing can contact OpenStreetMap tile services only when requested.

## Development verification and limitations

The initial implementation uses a shared structured planning-record model for many modules with custom forms. It provides core create/edit/delete, role-scoped workspaces, manual RSVPs, file uploads and CSV/print export. Further refinement is required for specialized workflows, full financial payment schedules, invitation editing/plus-one conversion, full activity history, reusable templates, custom document sharing, advanced report layout, complete backup/restore and mobile/visual UX verification. Do not represent these as finished.
