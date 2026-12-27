# Queerly Beloved

**Every kind of ever after.**

An inclusive, self-hosted wedding planning application, built with React, TypeScript, Django and PostgreSQL.

## Deploy

Copy `docker-compose.yml` to your Docker host and run:

```bash
docker compose up -d
```

Open your server's port 8080. On the first visit, create the administrator account in the web UI using the one-time setup code printed in the app container logs (view with Docker's log viewer or `docker compose logs app`). Choose a password of at least six characters; common and username-like passwords are still rejected; numeric-only passwords are allowed. After setup, sign in normally. The Compose stack creates persistent database, upload and secret volumes and does not require an .env file, email service or external account. See [deployment documentation](docs/deployment.md) for security and current limitations.

## Features

Wedding workspaces, local account management, mandatory first-login password changes, per-module access, onboarding, configurable dashboard, guest and household groups, manual RSVP tracking, tasks, event dates and ICS exports, venue/vendor records, expenses, seating layouts, private documents, attire, ceremony, reception, food, design, entertainment, media, travel, accommodation, gifts, timelines, notes, post-wedding wrap-up and CSV/print exports.

See [architecture](docs/architecture.md) and [authentication](docs/authentication.md). Specialized workflows and production hardening are still being refined; see the deployment documentation for known limitations.

## License

MIT
