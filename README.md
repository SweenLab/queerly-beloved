# Queerly Beloved

**Every kind of ever after.**

An inclusive, self-hosted wedding planning application, built with React, TypeScript, Django and PostgreSQL.

## Deploy

Copy `docker-compose.yml` to your Docker host and run:

```bash
docker compose up -d
docker compose exec app /app/entrypoint.sh python manage.py bootstrap_admin sween
```

Open your server's port 8080 and sign in. The Compose stack creates persistent database, upload and secret volumes and does not require an email service or an external account. See [deployment documentation](docs/deployment.md) for security and current limitations.

## Features

Wedding workspaces, local account management, mandatory first-login password changes, per-module access, onboarding, configurable dashboard, guest and household groups, manual RSVP tracking, tasks, event dates and ICS exports, venue/vendor records, expenses, seating layouts, private documents, attire, ceremony, reception, food, design, entertainment, media, travel, accommodation, gifts, timelines, notes, post-wedding wrap-up and CSV/print exports.

See [architecture](docs/architecture.md) and [authentication](docs/authentication.md). Specialized workflows and production hardening are still being refined; see the deployment documentation for known limitations.

## License

MIT
