# Self-hosting Queerly Beloved

The shipped Compose stack uses PostgreSQL, persistent upload storage and an automatically initialized local database password and Django secret. No .env file or external email service is required. The containers have fixed names: queerly-beloved-init, queerly-beloved-db and queerly-beloved. For multiple separate instances on one Docker engine, choose unique container names and host ports.

Run `docker compose up -d` with docker-compose.yml. Open port 8080 on the server when the app is healthy. On a fresh installation, the web UI displays the initial administrator form. Copy the one-time setup code from the app container logs:

```bash
docker compose logs app
```

Enter that code and choose the administrator username/password in the web UI. Keep the code private. Setup permanently locks after the first account is created, and existing installations skip setup. No terminal account-creation command is necessary.

To upgrade an existing installation, preserve its volumes and run `docker compose pull` followed by `docker compose up -d`. The database migration runs automatically on startup.

For the default local HTTP deployment, secure-cookie mode is disabled. Keep this port on the trusted local network or tailnet, not directly public. For production HTTPS, set `QB_SECURE_COOKIES: "1"`, restrict `DJANGO_ALLOWED_HOSTS` to your address/hostname, and configure the trusted proxy and `DJANGO_CSRF_TRUSTED_ORIGINS` if required. Back up database, uploads and secret volumes together. Never use `docker compose down -v` unless intentionally deleting all persistent wedding data.

The app does not require OCR, online RSVP, a wedding website, external authentication, or paid integration keys. Map viewing can contact OpenStreetMap tile services only when requested.

## Development verification and limitations

The initial implementation uses a shared structured planning-record model for many modules with custom forms. It provides core create/edit/delete, role-scoped workspaces, manual RSVPs, file uploads and CSV/print export. Further refinement is required for specialized workflows, full financial payment schedules, invitation editing/plus-one conversion, full activity history, reusable templates, custom document sharing, advanced report layout, complete backup/restore and mobile/visual UX verification. Do not represent these as finished.
