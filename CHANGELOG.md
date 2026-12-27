# Changelog

## v1.1.3 — 2026-12-27

- Allow numeric-only user-selected passwords with the existing six-character minimum. Common-password and username-similarity checks remain enabled; generated temporary passwords remain eight characters.

## v1.1.2 — 2026-12-27

- Use the requested explicit container names: init, postgres and queerlybeloved. Service names, image namespace, volumes and configuration are unchanged.

## v1.1.1 — 2026-12-27

- Give every Compose service a stable, explicit container name: queerly-beloved-init, queerly-beloved-db and queerly-beloved.
- Use the renamed justsween GitHub and GHCR namespace for the Compose image and container release pipeline.
- No changes to persistent volume definitions, service ports, authentication or wedding data.

## v1.1.0 — 2026-12-27

- Create the first administrator through a first-run web UI using an automatically generated one-time setup code from the app container logs. No terminal account creation or .env file is required.
- Persistently lock initial setup after successful creation, including on upgrades with existing users, and serialize competing claims.
- Automatically sign in the new administrator and continue into wedding onboarding.
- Set the minimum user-selected password length to six characters while retaining other password validators and eight-character generated temporary passwords.

## v1.0.0 — 2026-12-26

- Initial self-hosted application with approved Queerly Beloved identity, responsive navigation, wedding onboarding and multi-workspace support.
- Local administrator-created accounts with generated eight-character temporary passwords, mandatory password changes, session security and permission-scoped collaborators.
- Customizable dashboard with task counts, wedding countdown, budget summary, RSVP totals and calendar events.
- Planning records for venue and vendor research, costs, invitations, wedding party, seating, ceremony, reception, attire, food, music, photography, transportation, accommodations, gifts, documents, design, notes, timeline, honeymoon and post-wedding tasks.
- Named and household guest groups, manual per-event RSVP and meal tracking, scaled draggable seating plans with table shape, capacity and participant assignment.
- Private persistent document attachments, CSV exports, printable reports and individual calendar (.ics) exports.
- Docker Compose with PostgreSQL, permanent uploads and automatic secrets initialization.

### Known limitations

The initial implementation provides the shared planning workflows and core forms. Specialized payment installment handling, advanced invitation and guest editing, detailed vendor associations, reusable task templates, report types, custom file visibility, backup/restore UI and full visual acceptance testing still require refinement. OCR, public wedding websites and electronic RSVPs are deferred.
