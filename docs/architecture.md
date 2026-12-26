# Architecture and first-release scope

Queerly Beloved — Every kind of ever after.

Approved direction: responsive React / TypeScript / Vite; custom CSS; Django 5.2 LTS and Django REST Framework; PostgreSQL; private filesystem uploads; Docker Compose; interactive SVG seating plans; configurable map providers. MIT.

## Shared foundation

- Wedding is the planning workspace. Every wedding record is scoped to a wedding.
- Person is the reusable participant record; one person can have multiple roles. Membership is a separate authenticated account relationship. Persons do not automatically gain access.
- Event distinguishes wedding events from planning appointments and supports tentative or unknown dates.
- Task has many events and many people. Links must stay within their wedding.
- Dashboard preferences belong to each membership. Default: tasks at top (in progress, remaining, complete; remaining includes in progress), then countdown, budget, guest responses, upcoming events and payments. Widgets can ultimately be reordered, resized, enabled or hidden.
- Model validation in this first milestone is not a complete authorization boundary. All future write APIs must enforce wedding membership, row visibility, and relationship scoping, including bulk operations, before exposing any planning records.

## Planned module relationships

Guest invitation groups (individual, named second person or unnamed plus-one, household with unlimited named people and no plus-ones); per-person/per-event manually recorded RSVP and meal choice; wedding party roles; per-event seating plans; venue rooms with scaled dimensions; vendors and quotes; budgets, obligations and individual payments; attire and décor with optional quantities and group-selection snapshots; ceremony and reception activities; food and drinks; music and photo shot lists; travel, lodging, gifts and registries; notes and decisions; private document metadata and file versions; timeline, reporting, post-wedding wrap-up.

Group buttons Couple and ALL are standalone visual selections; switching to individual mode allows selecting named people. Resolve groups to distinct persons for counts without duplicate identities.

Documents: small upload button; filename-based editable title; category, vendor, status, deadline, visibility and notes; optional attachment. Store files persistently outside the public web root and check access for every download. Track metadata and file versions rather than copying the same file for each linked record.

OCR, public wedding websites and electronic RSVPs are deferred. Calendar integration is individual ICS export only. No external storage or booking service is mandatory.

## Delivery milestones

1. Shared models and tests.
2. Authentication and workspace-scoped APIs, database migrations, onboarding.
3. Responsive shell, branded design tokens, customizable dashboard.
4. Planning modules with linked records and delete confirmations.
5. Private file storage, map configuration, print and calendar exports.
6. PostgreSQL integration tests, permissions/security tests, deployment and release.

This is an implementation roadmap, not a claim that those features already exist.
